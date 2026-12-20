#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Задание 6.4. Проверяющая программа для метода резолюций.

Вход: текстовый файл, в котором заданы
  * КНФ (дизъюнкты-посылки) и
  * последовательность шагов резолюции (шаг = два родителя + заявленный
    дизъюнкт-резольвента).

Программа проверяет для каждого шага, что заявленный дизъюнкт действительно
следует из указанных родителей по правилу резолюции, и что последний
дизъюнкт последовательности пуст.

Формат входного файла описан в README.md.
Запуск:  python3 check_resolution.py examples/ok.txt
Коды возврата: 0 — вывод корректен, 1 — вывод некорректен, 2 — ошибка ввода.
"""

from __future__ import annotations

import sys

NEG = "¬"                                  # знак отрицания в выводе
NEG_PREFIXES = "~-!¬"                      # допустимые префиксы во входе
EMPTY_MARKS = {"<>", "[]", "()", "empty", "пусто", "□", "⊥", "0"}
ARROWS = ("->", "=>", "→", "⊢", "|-")
RULE = "─" * 66


class InputError(Exception):
    """Ошибка формата входного файла."""


# --------------------------------------------------------------- дизъюнкты --

def parse_literal(token: str) -> str:
    """'~A' -> '¬A',  'A' -> 'A'.  Двойное отрицание снимается."""
    negated = False
    while token and token[0] in NEG_PREFIXES:
        negated = not negated
        token = token[1:]
    if not token:
        raise InputError("не понял литерал: пустое имя переменной")
    return NEG + token if negated else token


def negate(literal: str) -> str:
    return literal[1:] if literal.startswith(NEG) else NEG + literal


def parse_clause(text: str) -> frozenset:
    """'A | ~B' -> {'A', '¬B'};  '<>' -> пустой дизъюнкт."""
    text = text.strip()
    if text == "" or text.lower() in EMPTY_MARKS:
        return frozenset()
    for separator in ("∨", "|", ",", ";"):
        text = text.replace(separator, " ")
    return frozenset(parse_literal(token) for token in text.split())


def fmt(clause: frozenset) -> str:
    """Дизъюнкт -> строка: 'A ∨ ¬B'; пустой -> '□'."""
    if not clause:
        return "□"
    ordered = sorted(clause, key=lambda lit: (lit.lstrip(NEG), lit.startswith(NEG)))
    return " ∨ ".join(ordered)


def resolve_all(c1: frozenset, c2: frozenset):
    """Все резольвенты пары дизъюнктов — по каждой контрарной паре.

    Возвращает список пар (литерал резолюции, резольвента).
    """
    found = []
    for lit in sorted(c1, key=lambda l: (l.lstrip(NEG), l.startswith(NEG))):
        if negate(lit) in c2:
            resolvent = (c1 - {lit}) | (c2 - {negate(lit)})
            found.append((lit, resolvent))
    return found


# ------------------------------------------------------------------ разбор --

class Step:
    __slots__ = ("cid", "parents", "claimed", "arrow")

    def __init__(self, cid, parents, claimed, arrow):
        self.cid = cid
        self.parents = parents
        self.claimed = claimed
        self.arrow = arrow


def parse_input(path: str):
    """Читает файл: возвращает (посылки КНФ, список шагов)."""
    clauses = {}
    steps = []
    section = "CNF"
    with open(path, encoding="utf-8") as fh:
        for lineno, raw in enumerate(fh, 1):
            line = raw.split("#")[0].strip()
            if not line:
                continue
            header = line.rstrip(":").upper()
            if header in ("CNF", "КНФ", "CLAUSES", "ДИЗЪЮНКТЫ"):
                section = "CNF"
                continue
            if header in ("STEPS", "ШАГИ", "ВЫВОД"):
                section = "STEPS"
                continue
            if ":" not in line:
                raise InputError(f"строка {lineno}: ожидается «номер: …», получено {line!r}")
            head, rest = line.split(":", 1)
            if not head.strip().isdigit():
                raise InputError(f"строка {lineno}: {head.strip()!r} — не номер дизъюнкта")
            cid = int(head)
            if cid < 1:
                raise InputError(f"строка {lineno}: номер дизъюнкта должен быть ≥ 1")
            if cid in clauses or any(s.cid == cid for s in steps):
                raise InputError(f"строка {lineno}: номер {cid} уже определён выше")
            arrow = next((a for a in ARROWS if a in rest), None)
            if section == "STEPS" or arrow is not None:
                if arrow is None:
                    raise InputError(f"строка {lineno}: в шаге нет стрелки '->'")
                left, right = rest.split(arrow, 1)
                parents = []
                for token in left.replace(",", " ").split():
                    if not token.isdigit():
                        raise InputError(f"строка {lineno}: {token!r} — не номер родителя")
                    parents.append(int(token))
                if len(parents) != 2:
                    raise InputError(
                        f"строка {lineno}: у шага резолюции должно быть ровно два родителя")
                steps.append(Step(cid, parents, parse_clause(right), arrow))
            else:
                clauses[cid] = parse_clause(rest)
    return clauses, steps


# ----------------------------------------------------------------- проверка --

def check(path: str) -> int:
    try:
        cnf, steps = parse_input(path)
    except InputError as err:
        print(f"ОШИБКА ФОРМАТА ВХОДА: {err}")
        return 2
    except OSError as err:
        print(f"ОШИБКА: не удалось прочитать файл: {err}")
        return 2

    print("Проверка вывода пустого дизъюнкта методом резолюций")
    print(f"Файл входа: {path}")
    print(RULE)
    print(f"Посылки КНФ ({len(cnf)} шт.):")
    for cid in sorted(cnf):
        print(f"  {cid}: {fmt(cnf[cid])}")
    if not steps:
        print(RULE)
        print("ИТОГ: шагов резолюции в файле нет.")
        print("ВЕРДИКТ: ВЫВОД НЕКОРРЕКТЕН — пустой дизъюнкт не выведен")
        return 1

    known = dict(cnf)          # определённые дизъюнкты: номер -> множество литералов
    failed = []                # номера ошибочных шагов
    for step in steps:
        p1, p2 = step.parents
        print(RULE)
        print(f"Шаг {step.cid}: резолюция дизъюнктов {p1} и {p2}")

        missing = [p for p in step.parents if p not in known]
        if missing:
            for parent in missing:
                hint = " (шаг признан ошибочным)" if parent in failed else " (нет такого дизъюнкта выше)"
                print(f"  родитель {parent}: НЕ ОПРЕДЕЛЁН{hint}")
            print(f"  заявлено: {fmt(step.claimed)}")
            print(f"  ВЕРДИКТ: FAIL — проверка невозможна: родитель {missing[0]} не определён")
            failed.append(step.cid)
            continue

        c1, c2 = known[p1], known[p2]
        print(f"  {p1}: {fmt(c1)}")
        print(f"  {p2}: {fmt(c2)}")

        variants = resolve_all(c1, c2)
        if not variants:
            print(f"  заявлено: {fmt(step.claimed)}")
            print(f"  ВЕРДИКТ: FAIL — в дизъюнктах {p1} и {p2} нет контрарной пары,"
                  f" резолюция невозможна")
            failed.append(step.cid)
            continue

        print("  возможные резолюции: " + "; ".join(
            f"по {lit} и {negate(lit)} → {fmt(res)}" for lit, res in variants))
        matches = [(lit, res) for lit, res in variants if res == step.claimed]
        print(f"  заявлено: {fmt(step.claimed)}")

        if matches:
            lit, resolvent = matches[0]
            if len(variants) > 1:
                print(f"  примечание: контрарных пар {len(variants)},"
                      f" заявленный дизъюнкт совпал с резольвентой по литералу {lit}")
            if any(negate(l) in resolvent for l in resolvent):
                print("  примечание: резольвента — тавтология (литерал и его отрицание)")
            print(f"  ВЕРДИКТ: OK — заявленный дизъюнкт является резольвентой"
                  f" клауз {p1} и {p2} по литералу {lit}")
            known[step.cid] = step.claimed
        else:
            shown = ", ".join(fmt(res) for _, res in variants)
            print(f"  фактический результат резолюции: {shown}")
            print(f"  ВЕРДИКТ: FAIL — заявленный дизъюнкт не следует"
                  f" из родителей {p1} и {p2}")
            failed.append(step.cid)

    print(RULE)
    total, bad = len(steps), len(failed)
    summary = f"ИТОГ: шагов {total}, корректных {total - bad}, ошибочных {bad}"
    if failed:
        summary += " (шаги: " + ", ".join(map(str, failed)) + ")"
    print(summary)

    last = steps[-1]
    if last.claimed:
        print(f"Последний дизъюнкт (шаг {last.cid}): {fmt(last.claimed)} — НЕ пуст")
    else:
        print(f"Последний дизъюнкт (шаг {last.cid}): □ — пуст")

    if bad == 0 and not last.claimed:
        print("ВЕРДИКТ: ВЫВОД ПУСТОГО ДИЗЪЮНКТА КОРРЕКТЕН —"
              " каждый шаг есть резолюция своих родителей, последний дизъюнкт пуст")
        return 0

    reasons = []
    if bad:
        reasons.append("ошибочные шаги: " + ", ".join(map(str, failed)))
    if last.claimed:
        reasons.append(f"последний дизъюнкт не пуст ({fmt(last.claimed)})")
    print("ВЕРДИКТ: ВЫВОД НЕКОРРЕКТЕН — " + "; ".join(reasons))
    return 1


def main(argv):
    if len(argv) != 2:
        print("Использование: python3 check_resolution.py <файл с КНФ и шагами>")
        return 2
    return check(argv[1])


if __name__ == "__main__":
    sys.exit(main(sys.argv))
