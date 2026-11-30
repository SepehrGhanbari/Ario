"""Bounded behavioral repair evaluation. Interpret expressions; never execute proposed code."""
from __future__ import annotations

import ast
import copy
import hashlib
import operator

SCHEMA = "ARIO-BEHAVIORAL-REPAIR-0.2"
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
        if n.id not in env:
            raise ValueError("unbound local")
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


def function_body(fn):
    return fn.body[1:] if ast.get_docstring(fn) is not None else fn.body


def validate_function(fn):
    """Bounded acyclic scalar subset; validate even unvisited branches."""
    if (fn.decorator_list or fn.args.posonlyargs or fn.args.kwonlyargs
            or fn.args.vararg or fn.args.kwarg or fn.args.defaults
            or len(fn.args.args)>6 or sum(1 for _ in ast.walk(fn))>300):
        raise ValueError("unsupported function")
    body = function_body(fn)
    names = {a.arg for a in fn.args.args}
    for node in ast.walk(fn):
        if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
            names.add(node.targets[0].id)
    def check(stmts, depth=0):
        if depth>8:
            raise ValueError("statement nesting")
        for stmt in stmts:
            if isinstance(stmt,ast.Assign) and len(stmt.targets)==1 and isinstance(stmt.targets[0],ast.Name):
                validate_expr(stmt.value,names)
            elif isinstance(stmt,ast.Return) and stmt.value is not None:
                validate_expr(stmt.value,names)
            elif isinstance(stmt,ast.If):
                validate_expr(stmt.test,names)
                check(stmt.body,depth+1)
                check(stmt.orelse,depth+1)
            else:
                raise ValueError("unsupported statement")
    check(body)
    return [a.arg for a in fn.args.args]


def interpret_function(fn, env):
    trace=[]
    def block(stmts):
        for stmt in stmts:
            trace.append(stmt.lineno)
            if isinstance(stmt,ast.Assign):
                env[stmt.targets[0].id]=interpret(stmt.value,env)
            elif isinstance(stmt,ast.Return):
                return True,interpret(stmt.value,env)
            elif isinstance(stmt,ast.If):
                take=bool(interpret(stmt.test,env))
                trace.append(f"{stmt.lineno}:{'T' if take else 'F'}")
                returned,v=block(stmt.body if take else stmt.orelse)
                if returned:
                    return True,v
        return False,None
    returned,v=block(function_body(fn))
    if not returned:
        raise ValueError("implicit return unsupported")
    return v,trace


def patch_bytes(raw, line, replacement):
    if (type(raw) is not bytes or len(raw)>128000 or type(line) is not int
            or type(replacement) is not str or not 1<=len(replacement)<=500
            or any(ord(c)<32 and c!="\t" or ord(c)==127 for c in replacement)
            or any(c in replacement for c in "\n\r\v\f\x1c\x1d\x1e\x85\u2028\u2029")):
        raise ValueError("input bounds")
    text=raw.decode("utf-8")
    if "\r" in text.replace("\r\n","") or "\x00" in text:
        raise ValueError("unsupported source framing")
    lines=text.splitlines(keepends=True)
    if not 1<=line<=len(lines) or len(lines)!=len(text.split("\n"))-int(text.endswith("\n")):
        raise ValueError("source line framing")
    prev=lines[line-1]
    if replacement.strip()==prev.strip():
        raise ValueError("no change")
    ending="\r\n" if prev.endswith("\r\n") else "\n" if prev.endswith("\n") else ""
    return "".join(lines[:line-1]+[replacement+ending]+lines[line:]).encode("utf-8")


def selected(tree,line):
    matches=[]
    for fn in tree.body:
        if not isinstance(fn,ast.FunctionDef):
            continue
        for stmt in ast.walk(fn):
            if not isinstance(stmt,(ast.Assign,ast.Return,ast.If)) or stmt.lineno!=line:
                continue
            field="test" if isinstance(stmt,ast.If) else "value"
            expr=getattr(stmt,field)
            if expr is not None and expr.end_lineno==line and (
                    isinstance(stmt,ast.If) or stmt.end_lineno==line):
                matches.append((fn,stmt,field))
    if len(matches)!=1:
        raise ValueError("not one supported expression site")
    return matches[0]


def evaluate(raw, line, replacement, cases):
    """Compare an exact expression edit in an acyclic scalar function.

    Model-supplied expectations are hypotheses, not an independent specification.
    """
    report = {"schema":SCHEMA,"status":"NOT_EVALUATED",
              "merge_authorized":False,"independent_oracle":False,
              "runtime_execution":False,"cases":[]}
    cases=normalize_cases(cases)
    if not cases:
        return dict(report,reason="NO_VALID_CASES")
    try:
        patched=patch_bytes(raw,line,replacement)
        old,new=ast.parse(raw),ast.parse(patched)
        compile(raw,"<ario-before>","exec")
        compile(patched,"<ario-after>","exec")
        fn,stmt,field=selected(old,line)
        candidate,new_stmt,new_field=selected(new,line)
        if fn.name!=candidate.name or type(stmt) is not type(new_stmt) or field!=new_field:
            raise ValueError("statement identity")
        names=validate_function(fn)
        if names!=validate_function(candidate) or any(len(c["args"])!=len(names) for c in cases):
            raise ValueError("argument count")
        check=copy.deepcopy(old)
        _,site,_=selected(check,line)
        setattr(site,field,getattr(new_stmt,field))
        if ast.dump(check)!=ast.dump(new):
            raise ValueError("unexpected AST change")
        report.update(function=fn.name,line=line,edit_kind=type(stmt).__name__,
            before_sha256=hashlib.sha256(raw).hexdigest(),
            after_sha256=hashlib.sha256(patched).hexdigest())
        def outcome(function, env):
            try:
                value,trace=interpret_function(function,dict(env))
                return {"value":value,"trace":trace}
            except (ValueError,TypeError,ArithmeticError):
                return {"status":"UNSUPPORTED_OR_ERROR"}
        def matches_expected(o,expected):
            return "value" in o and type(o["value"]) is type(expected) and o["value"]==expected
        for case in cases:
            env=dict(zip(names,case["args"]))
            b,a=outcome(fn,env),outcome(candidate,env)
            report["cases"].append(dict(case,before={k:v for k,v in b.items() if k!="trace"},after={k:v for k,v in a.items() if k!="trace"},
                before_trace=b.get("trace",[]),after_trace=a.get("trace",[]),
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
