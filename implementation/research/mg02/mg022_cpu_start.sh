#!/usr/bin/env bash
set -euo pipefail
work="$RUNNER_TEMP/mg022-model"
result="$RUNNER_TEMP/mg022-readiness"
mkdir -p "$work/runtime" "$work/model"
cd "$work"
curl --fail --silent --show-error --location --max-time 300 --retry 2 -o runtime.tar.gz 'https://github.com/ggml-org/llama.cpp/releases/download/b12644/llama-b12644-bin-ubuntu-x64.tar.gz'
echo '7cff30bdd348bd2cf1b999e9323c97491d77dab4f5ce129629f590d75f9e6756  runtime.tar.gz' | sha256sum -c -
tar -xzf runtime.tar.gz -C runtime
cd "$work/model"
base='https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF/resolve/bb5d59e06d9551d752d08b292a50eb208b07ab1f'
for part in 00001 00002; do
  name="qwen2.5-7b-instruct-q4_k_m-$part-of-00002.gguf"
  curl --fail --silent --show-error --location --max-time 1200 --retry 2 -o "$name" "$base/$name"
done
echo 'dfce12e3862a5283ccfb88221b48480e58745165de856439950d0f22590580db  qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf' | sha256sum -c -
echo '539cf93f78e887edea1c04e2d7d8cdaca9d01dae9c9025bcb8accbe29df3d72a  qwen2.5-7b-instruct-q4_k_m-00002-of-00002.gguf' | sha256sum -c -
server="$(find "$work/runtime" -type f -name llama-server -print -quit)"
test -n "$server"
# The archive is the pre-existing pin. Independently bind the executable
# to the exact archive member, then record its actual SHA-256.
member="$(tar -tzf "$work/runtime.tar.gz" | grep -E '(^|/)llama-server$')"
test "$(printf '%s\n' "$member" | wc -l)" -eq 1
test "$(tar -xOzf "$work/runtime.tar.gz" "$member" | sha256sum | cut -d' ' -f1)" = "$(sha256sum "$server" | cut -d' ' -f1)"
echo "fb5f06fa827e801f14c82bd32bf7177ff029f50dd85e40e37339f8477dd58787  $server" | sha256sum -c -
sha256sum "$work/runtime.tar.gz" "$server" *.gguf > "$result/model-verification.txt"
LD_LIBRARY_PATH="$(dirname "$server")" "$server" --version > "$result/server-version.txt" 2>&1

set -euo pipefail
work="$RUNNER_TEMP/mg022-model"
result="$RUNNER_TEMP/mg022-readiness"
server="$(find "$work/runtime" -type f -name llama-server -print -quit)"
cd "$work/model"
export LD_LIBRARY_PATH="$(dirname "$server")"
args=(-m qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf --host 127.0.0.1 --port 18080 --ctx-size 12288 --parallel 1 --batch-size 256 --ubatch-size 128 --alias mg02-qwen7b --threads 4 --n-gpu-layers 0 --no-warmup)
printf '%s\n' "$server" "${args[@]}" > "$result/server-args.txt"
nohup "$server" "${args[@]}" > "$result/server.log" 2>&1 < /dev/null &
echo $! > "$work/server.pid"
for attempt in $(seq 1 300); do
  if curl --fail --silent --noproxy '*' http://127.0.0.1:18080/health > "$result/initial-health.json"; then
    ps -o pid,rss,vsz,cmd -p "$(cat "$work/server.pid")" > "$result/server-process.txt"
    free -b > "$result/memory-loaded.txt"
    exit 0
  fi
  if ! kill -0 "$(cat "$work/server.pid")" 2>/dev/null; then break; fi
  sleep 2
done
tail -100 "$result/server.log" || true
exit 1
