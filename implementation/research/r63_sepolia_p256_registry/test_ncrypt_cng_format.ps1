# R63 research-only Windows CNG format probe.
# Creates an ephemeral P-256 key, calls NCryptSignHash/NCryptVerifySignature
# directly, and constructs the EIP-7951 160-byte input. No key is persisted.
# This does NOT test a TPM KSP, Surface hardware, EIP-7951 execution, or authority.

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) {
    throw "This probe requires Windows CNG."
}

$nativeSource = @'
using System;
using System.Runtime.InteropServices;

public static class ArioR63NcryptNative
{
    [DllImport("ncrypt.dll", ExactSpelling = true)]
    public static extern uint NCryptSignHash(
        IntPtr hKey,
        IntPtr pPaddingInfo,
        [In] byte[] pbHashValue,
        uint cbHashValue,
        [Out] byte[] pbSignature,
        uint cbSignature,
        out uint pcbResult,
        uint dwFlags);

    [DllImport("ncrypt.dll", ExactSpelling = true)]
    public static extern uint NCryptVerifySignature(
        IntPtr hKey,
        IntPtr pPaddingInfo,
        [In] byte[] pbHashValue,
        uint cbHashValue,
        [In] byte[] pbSignature,
        uint cbSignature,
        uint dwFlags);

    public static int Compare32(byte[] left, byte[] right)
    {
        if (left == null || right == null || left.Length != 32 || right.Length != 32)
            throw new ArgumentException("Expected two 32-byte unsigned integers.");
        for (int i = 0; i < 32; i++)
        {
            if (left[i] < right[i]) return -1;
            if (left[i] > right[i]) return 1;
        }
        return 0;
    }

    // Fixed-width unsigned big-endian subtraction. Requires left >= right.
    public static byte[] Subtract32(byte[] left, byte[] right)
    {
        if (Compare32(left, right) < 0)
            throw new ArgumentException("Unsigned subtraction would underflow.");
        byte[] result = new byte[32];
        int borrow = 0;
        for (int i = 31; i >= 0; i--)
        {
            int value = left[i] - right[i] - borrow;
            if (value < 0)
            {
                value += 256;
                borrow = 1;
            }
            else
            {
                borrow = 0;
            }
            result[i] = (byte)value;
        }
        if (borrow != 0) throw new InvalidOperationException("Unexpected subtraction underflow.");
        return result;
    }
}
'@

Add-Type -TypeDefinition $nativeSource -Language CSharp

$curveN = [Convert]::FromHexString("FFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551")
$halfN  = [Convert]::FromHexString("7FFFFFFF800000007FFFFFFFFFFFFFFFDE737D56D38BCF4279DCE5617E3192A8")

$key = $null
$safeHandle = $null
$handleRefAdded = $false

try {
    # No key name means CLR-managed ephemeral key; it is not persisted.
    $key = [System.Security.Cryptography.CngKey]::Create(
        [System.Security.Cryptography.CngAlgorithm]::ECDsaP256
    )

    # A null KeyName is the documented persistence boundary for CLR-created CNG keys.
    # If a provider unexpectedly returns a name, delete that test key before failing.
    if ($null -ne $key.KeyName) {
        $unexpectedName = $key.KeyName
        $key.Delete()
        $key = $null
        throw ("CNG provider created a named key unexpectedly; deleted test key '{0}'." -f $unexpectedName)
    }
    if (-not $key.IsEphemeral) {
        throw "CNG reports IsEphemeral=false despite a null KeyName; stop rather than assume persistence semantics."
    }
    $providerName = $key.Provider.Provider

    $safeHandle = $key.Handle
    $safeHandle.DangerousAddRef([ref]$handleRefAdded)
    if (-not $handleRefAdded) {
        throw "Could not retain the CNG key handle for the native call."
    }
    $nativeHandle = $safeHandle.DangerousGetHandle()

    $message = [System.Text.Encoding]::UTF8.GetBytes(
        "Ario R63 ephemeral Windows CNG / EIP-7951 format probe v1"
    )
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try {
        $digest = $sha.ComputeHash($message)
    }
    finally {
        $sha.Dispose()
    }
    if ($digest.Length -ne 32) { throw "SHA-256 digest length was not 32 bytes." }

    # NCryptSignHash receives the pre-hashed 32-byte digest.
    $nativeSignature = New-Object byte[] 64
    [uint32]$written = 0
    $signStatus = [ArioR63NcryptNative]::NCryptSignHash(
        $nativeHandle,
        [IntPtr]::Zero,
        $digest,
        [uint32]$digest.Length,
        $nativeSignature,
        [uint32]$nativeSignature.Length,
        [ref]$written,
        [uint32]0
    )
    if ($signStatus -ne 0) {
        throw ("NCryptSignHash failed: 0x{0:X8}" -f $signStatus)
    }
    if ($written -ne 64) {
        throw ("P-256 NCryptSignHash returned {0} bytes; expected exactly 64." -f $written)
    }

    # Verify the original native result before any application-level normalization.
    $verifyOriginal = [ArioR63NcryptNative]::NCryptVerifySignature(
        $nativeHandle,
        [IntPtr]::Zero,
        $digest,
        [uint32]$digest.Length,
        $nativeSignature,
        [uint32]$nativeSignature.Length,
        [uint32]0
    )
    if ($verifyOriginal -ne 0) {
        throw ("NCryptVerifySignature rejected the original output: 0x{0:X8}" -f $verifyOriginal)
    }

    # The CNG ECDSA P-256 output is expected to be fixed-width IEEE-P1363 r||s.
    $r = New-Object byte[] 32
    $s = New-Object byte[] 32
    [Buffer]::BlockCopy($nativeSignature, 0, $r, 0, 32)
    [Buffer]::BlockCopy($nativeSignature, 32, $s, 0, 32)

    $zero = New-Object byte[] 32
    if ([ArioR63NcryptNative]::Compare32($r, $zero) -le 0 -or
        [ArioR63NcryptNative]::Compare32($r, $curveN) -ge 0) {
        throw "Native r scalar was outside 0 < r < curve order."
    }
    if ([ArioR63NcryptNative]::Compare32($s, $zero) -le 0 -or
        [ArioR63NcryptNative]::Compare32($s, $curveN) -ge 0) {
        throw "Native s scalar was outside 0 < s < curve order."
    }

    # EIP-7951 itself accepts high-S. Ario's contract profile chooses low-S.
    $highSNormalized = $false
    if ([ArioR63NcryptNative]::Compare32($s, $halfN) -gt 0) {
        $s = [ArioR63NcryptNative]::Subtract32($curveN, $s)
        $highSNormalized = $true
    }
    if ([ArioR63NcryptNative]::Compare32($s, $halfN) -gt 0) {
        throw "Low-S normalization failed."
    }

    $canonicalSignature = New-Object byte[] 64
    [Buffer]::BlockCopy($r, 0, $canonicalSignature, 0, 32)
    [Buffer]::BlockCopy($s, 0, $canonicalSignature, 32, 32)

    # Verify again after low-S canonicalization.
    $verifyCanonical = [ArioR63NcryptNative]::NCryptVerifySignature(
        $nativeHandle,
        [IntPtr]::Zero,
        $digest,
        [uint32]$digest.Length,
        $canonicalSignature,
        [uint32]$canonicalSignature.Length,
        [uint32]0
    )
    if ($verifyCanonical -ne 0) {
        throw ("NCryptVerifySignature rejected low-S canonical form: 0x{0:X8}" -f $verifyCanonical)
    }

    # Construct the mathematically equivalent high-S twin. This guarantees that
    # the high-S path is exercised even when NCryptSignHash happened to emit low-S.
    $highS = [ArioR63NcryptNative]::Subtract32($curveN, $s)
    if ([ArioR63NcryptNative]::Compare32($highS, $halfN) -le 0) {
        throw "Constructed high-S twin did not exceed half the curve order."
    }
    $highSSignature = New-Object byte[] 64
    [Buffer]::BlockCopy($r, 0, $highSSignature, 0, 32)
    [Buffer]::BlockCopy($highS, 0, $highSSignature, 32, 32)
    $verifyHighS = [ArioR63NcryptNative]::NCryptVerifySignature(
        $nativeHandle,
        [IntPtr]::Zero,
        $digest,
        [uint32]$digest.Length,
        $highSSignature,
        [uint32]$highSSignature.Length,
        [uint32]0
    )
    if ($verifyHighS -ne 0) {
        throw ("NCryptVerifySignature rejected the mathematically equivalent high-S form: 0x{0:X8}" -f $verifyHighS)
    }
    if ([ArioR63NcryptNative]::Compare32(
        [ArioR63NcryptNative]::Subtract32($curveN, $highS), $s
    ) -ne 0) {
        throw "High-S to low-S normalization did not recover the canonical scalar."
    }

    # BCRYPT_ECCPUBLIC_BLOB: 8-byte header followed by 32-byte big-endian X and Y.
    $publicBlob = $key.Export([System.Security.Cryptography.CngKeyBlobFormat]::EccPublicBlob)
    if ($publicBlob.Length -ne 72) {
        throw ("P-256 public blob length was {0}; expected 72." -f $publicBlob.Length)
    }
    $coordinateBytes = [BitConverter]::ToUInt32($publicBlob, 4)
    if ($coordinateBytes -ne 32) {
        throw ("P-256 public blob cbKey was {0}; expected 32." -f $coordinateBytes)
    }

    $qx = New-Object byte[] 32
    $qy = New-Object byte[] 32
    [Buffer]::BlockCopy($publicBlob, 8, $qx, 0, 32)
    [Buffer]::BlockCopy($publicBlob, 40, $qy, 0, 32)

    $precompileInput = New-Object byte[] 160
    [Buffer]::BlockCopy($digest, 0, $precompileInput, 0, 32)
    [Buffer]::BlockCopy($r, 0, $precompileInput, 32, 32)
    [Buffer]::BlockCopy($s, 0, $precompileInput, 64, 32)
    [Buffer]::BlockCopy($qx, 0, $precompileInput, 96, 32)
    [Buffer]::BlockCopy($qy, 0, $precompileInput, 128, 32)

    if ($precompileInput.Length -ne 160) {
        throw "Constructed P256VERIFY input was not exactly 160 bytes."
    }

    # Retain only public test material so an independent implementation can
    # verify the exact signature produced by NCryptSignHash.
    $sample = [ordered]@{
        schema = "ARIO_R63_CNG_CAPTURE_V1"
        message_utf8 = [System.Text.Encoding]::UTF8.GetString($message)
        digest_sha256 = [Convert]::ToHexString($digest)
        signature_low_s_p1363 = [Convert]::ToHexString($canonicalSignature)
        signature_high_s_p1363 = [Convert]::ToHexString($highSSignature)
        public_qx = [Convert]::ToHexString($qx)
        public_qy = [Convert]::ToHexString($qy)
        p256verify_input = [Convert]::ToHexString($precompileInput)
    }
    $samplePath = Join-Path $env:TEMP "ario-r63-cng-capture.json"
    $sampleJson = $sample | ConvertTo-Json -Depth 4 -Compress
    [System.IO.File]::WriteAllText(
        $samplePath,
        $sampleJson,
        [System.Text.UTF8Encoding]::new($false)
    )

    # Report shapes and checks only; never export private material.
    [pscustomobject]@{
        RESULT                         = "PASS"
        KEY_KIND                       = "EPHEMERAL_CNG_P256"
        KEY_STORAGE_PROVIDER           = $providerName
        KEY_PERSISTED                  = $false
        NCRYPT_SIGNHASH_STATUS         = "SUCCESS"
        NCRYPT_SIGNATURE_BYTES         = [int]$written
        NCRYPT_VERIFY_ORIGINAL          = "PASS"
        SIGNATURE_ENCODING             = "IEEE_P1363_FIXED_WIDTH_R||S_BIG_ENDIAN"
        LOW_S_NORMALIZED               = $true
        HIGH_S_WAS_NORMALIZED          = $highSNormalized
        NCRYPT_VERIFY_CANONICAL         = "PASS"
        NCRYPT_VERIFY_HIGH_S_TWIN       = "PASS"
        PUBLIC_BLOB_BYTES              = $publicBlob.Length
        PUBLIC_COORDINATE_BYTES        = [int]$coordinateBytes
        EIP7951_INPUT_BYTES            = $precompileInput.Length
        PUBLIC_SAMPLE_PATH             = $samplePath
        REAL_EIP7951_EXECUTION         = "SEPARATE_READ_ONLY_ETH_CALL_STEP"
        TPM_KSP_OR_SURFACE             = "NOT_TESTED"
        PRODUCTION_AUTHORITY           = "NONE"
    } | Format-List
}
finally {
    if ($handleRefAdded -and $null -ne $safeHandle) {
        $safeHandle.DangerousRelease()
    }
    if ($null -ne $safeHandle) {
        $safeHandle.Dispose()
    }
    if ($null -ne $key) {
        $key.Dispose()
    }
}
