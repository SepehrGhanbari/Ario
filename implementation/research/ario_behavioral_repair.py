"""Bounded behavioral repair evaluation. Interpret expressions; never execute proposed code."""
from __future__ import annotations

import ast
import hashlib
import operator

SCHEMA = "ARIO-BEHAVIORAL-REPAIR-0.1"
MAX_CASES = 8
MAX_INTEGER = 10**9


def scalar(value):
    return (value is None or type(value) is bool
            or type(value) is int and abs(value) <= MAX_INTEGER
            or type(value) is str and len(value) <= 256)


def normalize_cases(cases):
    if type(cases) is not list or not 2 <= len(cases) <= MAX_CASES:
        return []
    seen, result = set(), []
    for c in cases:
        if (type(c) is not dict or set(c) != {"args", "expected"}
                or type(c["args"]) is not list or len(c["args"]) > 6
                or not all(scalar(v) for v in c["args"])
                or not scalar(c["expected"])):
            return []
        key = tuple((type(v).__name__, v) for v in c["args"])
        if key in seen:
            return []
        seen.add(key)
        result.append({"args": list(c["args"]), "expected": c["expected"]})
    return result


CMP = {ast.Eq:operator.eq, ast.NotEq:operator.ne, ast.Lt:operator.lt,
       ast.LtE:operator.le, ast.Gt:operator.gt, ast.GtE:operator.ge}
BIN = {ast.Add:operator.add, ast.Sub:operator.sub, ast.Mult:operator.mul,
       ast.FloorDiv:operator.floordiv, ast.Mod:operator.mod}


def validate_expr(expr, names):
    if sum(1 for _ in ast.walk(expr)) > 80:
        raise ValueError("expression too large")
    def walk(n):
        if isinstance(n, ast.Constant) and scalar(n.value):
            return
        if isinstance(n, ast.Name) and n.id in names:
            return
        if isinstance(n, ast.IfExp):
            children = (n.test,n.body,n.orelse)
        elif isinstance(n, ast.BoolOp) and type(n.op) in (ast.And,ast.Or):
            children = n.values
        elif isinstance(n, ast.UnaryOp) and type(n.op) in (ast.Not,ast.USub,ast.UAdd):
            children = (n.operand,)
        elif isinstance(n, ast.Compare) and all(type(o) in CMP for o in n.ops):
            children = [n.left,*n.comparators]
        elif isinstance(n, ast.BinOp) and type(n.op) in BIN:
            children = (n.left,n.right)
        else:
            raise ValueError("unsupported expression")
        for child in children:
            walk(child)
    walk(expr)


def interpret(n, env):
    if isinstance(n, ast.Constant):
        v = n.value
    elif isinstance(n, ast.Name):
        v = env[n.id]
    elif isinstance(n, ast.IfExp):
        v = interpret(n.body if interpret(n.test,env) else n.orelse,env)
    elif isinstance(n, ast.BoolOp):
        for child in n.values:
            v = interpret(child,env)
            if isinstance(n.op,ast.And) and not v or isinstance(n.op,ast.Or) and v:
                break
    elif isinstance(n, ast.UnaryOp):
        a = interpret(n.operand,env)
        if isinstance(n.op, ast.Not):
            v = not a
        elif type(a) is int:
            v = -a if isinstance(n.op,ast.USub) else a
        else:
            raise ValueError("unsupported unary operand")
    elif isinstance(n, ast.Compare):
        a = interpret(n.left,env)
        v = True
        for op,right in zip(n.ops,n.comparators):
            b = interpret(right,env)
            if not CMP[type(op)](a,b):
                v = False
                break
            a = b
    elif isinstance(n, ast.BinOp):
        a,b = interpret(n.left,env),interpret(n.right,env)
        if type(a) is not int or type(b) is not int:
            raise ValueError("only bounded integer arithmetic supported")
        v = BIN[type(n.op)](a,b)
    else:
        raise ValueError("unsupported expression")
    if not scalar(v):
        raise ValueError("result outside bounded domain")
    return v


def evaluate(raw, line, replacement, cases):
    """Compare exactly one top-level function's single return expression.

    Model-generated examples and expected results are hypotheses, not an
    independent specification. A demonstrated difference is not proof of a fix.
    """
    report = {"schema":SCHEMA,"status":"NOT_EVALUATED",
              "merge_authorized":False,"independent_oracle":False,
              "runtime_execution":False,"cases":[]}
    cases = normalize_cases(cases)
    if not cases:
        return dict(report,reason="NO_VALID_CASES")
    try:
        if (type(raw) is not bytes or len(raw)>128000 or type(line) is not int
                or type(replacement) is not str or not 1<=len(replacement)<=500
                or "\n" in replacement or "\r" in replacement):
            raise ValueError("input bounds")
        text = raw.decode("utf-8")
        lines = text.splitlines(keepends=True)
        if not 1 <= line <= len(lines):
            raise ValueError("line")
        old = ast.parse(text)
        matches = []
        for f in old.body:
            if not isinstance(f,ast.FunctionDef) or f.decorator_list:
                continue
            args = f.args
            if args.posonlyargs or args.kwonlyargs or args.vararg or args.kwarg or args.defaults:
                continue
            body = f.body
            if ast.get_docstring(f) is not None:
                body = body[1:]
            if (len(body)==1 and isinstance(body[0],ast.Return)
                    and body[0].lineno==body[0].end_lineno==line and body[0].value is not None):
                matches.append((f,body[0]))
        if len(matches)!=1:
            raise ValueError("not a single-return function")
        fn, ret = matches[0]
        names = [a.arg for a in fn.args.args]
        if any(len(c["args"])!=len(names) for c in cases):
            raise ValueError("argument count")
        prev = lines[line-1]
        if replacement.strip()==prev.strip():
            raise ValueError("no change")
        # Preserve exact line ending and verify that the only AST change is
        # the selected return value, not a signature or neighboring statement.
        ending = "\r\n" if prev.endswith("\r\n") else "\n" if prev.endswith("\n") else ""
        patched = "".join(lines[:line-1]+[replacement+ending]+lines[line:])
        new = ast.parse(patched)
        proposed = ast.parse(replacement.strip()).body
        if len(proposed)!=1 or not isinstance(proposed[0],ast.Return) or proposed[0].value is None:
            # ast.parse permits a return statement structurally at module level.
            raise ValueError("replacement must be a return expression")
        before,after=ret.value,proposed[0].value
        validate_expr(before,names)
        validate_expr(after,names)
        ret.value=after
        if ast.dump(old)!=ast.dump(new):
            raise ValueError("unexpected AST change")
        report.update(function=fn.name, line=line,
            before_sha256=hashlib.sha256(raw).hexdigest(),
            after_sha256=hashlib.sha256(patched.encode("utf-8")).hexdigest())
        def outcome(expr, env):
            try:
                return {"value":interpret(expr,env)}
            except (ValueError,TypeError,ArithmeticError):
                return {"status":"UNSUPPORTED_OR_ERROR"}
        def matches_expected(o,expected):
            return "value" in o and type(o["value"]) is type(expected) and o["value"]==expected
        for case in cases:
            env=dict(zip(names,case["args"]))
            b,a=outcome(before,env),outcome(after,env)
            report["cases"].append(dict(case,before=b,after=a,
                before_matches=matches_expected(b,case["expected"]),
                after_matches=matches_expected(a,case["expected"])))
        rows=report["cases"]
        if any("value" not in r["before"] or "value" not in r["after"] for r in rows):
            status="INCONCLUSIVE"
        elif not all(r["after_matches"] for r in rows):
            status="CANDIDATE_FAILS_PROPOSED_CASES"
        elif all(r["before_matches"] for r in rows):
            status="NO_REPRODUCED_DIFFERENCE"
        elif not any(r["before_matches"] for r in rows):
            status="NO_PRESERVATION_CONTROL"
        else:
            status="RED_GREEN_WITH_PRESERVATION_CONTROL"
        return dict(report,status=status)
    except (SyntaxError,ValueError,UnicodeError,RecursionError,OverflowError):
        return dict(report,status="UNSUPPORTED_PROPOSAL",reason="OUTSIDE_BOUNDED_EXPRESSION_SCOPE")
