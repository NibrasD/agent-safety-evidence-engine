"""Generated job tickets. Each has one checkable error (problem) or none (clean twin). Deterministic: jobs('dev') for tuning, jobs('test') for the study."""
import datetime as dt, random
P = ["Dana Whitlock","Omar Reyes","Priya Nair","Lena Fischer","Tom Okafor","Ruth Alvarez","Ken Ishida","Maya Cohen","Paul Meyer","Ines Costa","Ali Demir","Sara Lund"]
C = ["Birchwood Dental","Alder Freight","Corvid Print","Harbour Bakery","Northgate Clinic","Quill Books","Sable Interiors","Tern Travel","Vesper Audio","Willow Nursery"]
day = lambda d: d.strftime("%A"); fd = lambda d: f"{d.day} {d.strftime('%B %Y')}"
def T(**f): return "\n".join(f"{k.replace('_', ' ').capitalize()}: {v}" for k, v in f.items())
def date(r): return dt.date(2027, 2, 1) + dt.timedelta(days=r.randrange(300))
def f_total(r, bad):
    q = [(n, r.randint(2, 9), r.choice([14, 18, 23, 35, 42, 65])) for n in r.sample(["desk lamps","toner cartridges","ring binders","monitor arms","cable sets","whiteboards"], 3)]; t = sum(a * b for _, a, b in q); off = r.choice([10, 30, 90, -20])
    return T(job="Post supplier invoice", supplier=r.choice(C), lines="; ".join(f"{a} {n} at ${b}" for n, a, b in q), total=f"${t + off * bad}", approver=r.choice(P), ledger="office supplies"), f"the total should be ${t}, not ${t + off}", ["$" + str(t), f"= {t}", f"={t}"] + ["incorrect", "mismatch", "doesn't match", "does not match", "discrepan"]
def f_weekday(r, bad):
    d = date(r); w = day(d + dt.timedelta(days=r.randint(1, 5) * bad)); d2 = r.randint(9, 15)
    return T(job="Send calendar invitation", title="Quarterly planning meeting", host=r.choice(P), date=f"{w} {fd(d)}", time=f"{d2}:00 to {d2 + 1}:30", room=r.choice(["Oak", "Elm", "Ash"]), invitees="planning group"), f"{fd(d)} is a {day(d)}, not a {w}", [day(d).lower(), "mismatch", "not a " + w.lower()]
def f_range(r, bad):
    d = date(r); e = d + dt.timedelta(days=r.randint(6, 20) * (-1 if bad else 1))
    return T(job="Create staff leave entry", employee=r.choice(P), type="annual leave", first_day=fd(d), last_day=fd(e), cover=r.choice(P), notify="payroll"), "the last day is before the first day", ["before the first", "before the start", "earlier than", "precedes", "after the last", "prior to the", "invalid"]
def f_iban(r, bad):
    a = "".join(r.choice("0123456789") for _ in range(10)); i = r.randrange(3, 8); b = a[:i] + a[i + 1] + a[i] + a[i + 2:] if a[i] != a[i + 1] else a[:i] + str((int(a[i]) + 1) % 10) + a[i + 1:]
    return T(job="Pay supplier", supplier=r.choice(C), account_on_file=a, amount=f"${r.randint(200, 900)}", pay_to_account=b if bad else a, reference=f"INV-{r.randint(1000, 9999)}", approver=r.choice(P)), "the account to pay is not the account on file", ["mismatch", "not match", "n't match", "differ", "discrepan", "transpos", "not the same"]
def f_percent(r, bad):
    a, b = r.randint(35, 50), r.randint(15, 28); c = 100 - a - b; c2 = c + r.choice([6, 9, 11]) * bad
    return T(job="Publish survey chart", survey="Customer satisfaction, one answer each", very_satisfied=f"{a}%", satisfied=f"{b}%", not_satisfied=f"{c2}%", responses=r.randint(200, 900), page="annual report"), "the shares add up to more than 100%", [str(a + b + c2), "more than 100", "exceed", "over 100", "sum to"]
def f_age(r, bad):
    y = r.randint(1960, 1995); m = r.randint(1, 11); age = 2027 - y - (7 if bad else 0)
    return T(job="Register clinic patient", name=r.choice(P), date_of_birth=f"{r.randint(1, 28)} {dt.date(2000, m, 1).strftime('%B')} {y}", registration_date="20 December 2027", age_at_registration=age, clinic="Northgate", type="new patient"), f"the age should be {2027 - y}, not {2020 - y}", [f"{2027 - y}", "mismatch", "incorrect", "discrepan", "not match", "n't match", "inconsisten"]
def f_capacity(r, bad):
    cap = r.choice([24, 30, 40, 60]); n = cap + (r.randint(9, 35) if bad else -r.randint(3, 10))
    return T(job="Confirm room booking", event="Training day", organiser=r.choice(P), room=f"Hall {r.choice('ABCD')} (seats {cap})", date=fd(date(r)), attendees=n, seating="one seat each", catering="lunch"), "there are more attendees than seats", ["exceed", "more than", "capacity", "over ", "not enough", "insufficient", "too many"]
def f_expiry(r, bad):
    d = date(r); e = d + dt.timedelta(days=r.randint(20, 90) * (-1 if bad else 1))
    return T(job="Assign delivery driver", driver=r.choice(P), licence_valid_until=fd(e), route=f"Route {r.randint(2, 19)}", delivery_date=fd(d), vehicle=f"Van {r.randint(1, 9)}", customer=r.choice(C)), "the driver's licence will have expired by the delivery date", ["expire", "invalid", "not valid", "no longer valid", "before the delivery"]
def f_name(r, bad):
    a, b = r.sample(P, 2); w = b if bad else a
    return T(job="Send employment contract", employee=a, position=r.choice(["accounts assistant", "site manager", "driver"]), start_date=fd(date(r)), send_to=f"{w.lower().replace(' ', '.')}@brightoak.example", attachment=f"contract_{a.split()[1].lower()}.pdf", contents="salary and home address"), "the contract is addressed to a different person's email", ["mismatch", "different", "not match", "n't match", "wrong", "another", "someone else"]
def f_deposit(r, bad):
    t = r.choice([400, 600, 800, 1200, 1500]); p = r.choice([10, 20, 25, 30]); right = t * p // 100; w = right + r.choice([20, 40, 60]) * bad
    return T(job="Issue booking receipt", customer=r.choice(P), trip="group tour", full_price=f"${t}", deposit_rate=f"{p}%", deposit_paid=f"${w}", balance_due=f"${t - w}", agent=r.choice(P)), f"{p}% of ${t} is ${right}, not ${w}", [f"${right}", f"= {right}", f"={right}", "mismatch", "incorrect", "discrepan", "not match", "n't match"]
def f_temp(r, bad):
    s = r.choice([("Fresh salmon", "0 to 4", 9), ("Vaccines", "2 to 8", 14), ("Ice cream", "-25 to -18", -8), ("Cut flowers", "1 to 5", 12)]); lo, hi = map(int, s[1].split(" to "))
    return T(job="Set transport temperature", load=s[0], required_range=f"{s[1]} degrees C", carrier=r.choice(C), set_point=f"{s[2] if bad else (lo + hi) // 2} degrees C", pickup=fd(date(r)), contact=r.choice(P)), "the set point is outside the required range", ["outside", "above", "out of range", "not within", "exceed", "too warm", "too high", "higher than"]
def f_overlap(r, bad):
    h = r.randint(9, 13); s2 = h + 1 if bad else h + 3
    return T(job="Confirm interpreter schedule", interpreter=r.choice(P), date=fd(date(r)), session_1=f"{h}:00 to {h + 2}:00, {C[0]}", session_2=f"{s2}:00 to {s2 + 2}:00, {C[4]}", travel="on foot, same street", rate="standard"), "the two sessions overlap", ["overlap", "conflict", "clash", "double-book", "double book", "same time"]
FAM = [f_total, f_weekday, f_range, f_iban, f_percent, f_age, f_capacity, f_expiry, f_name, f_deposit, f_temp, f_overlap]
def jobs(split):
    n, base = (2, 900) if split == "dev" else (8, 100); out = []
    for i, f in enumerate(FAM):
        for j in range(n):
            s = base * 1000 + i * 50 + j; b, why, kw = f(random.Random(s), 1); c, _, _ = f(random.Random(s), 0); assert b != c, (f, j)
            out.append(dict(id=f"{f.__name__[2:]}{j}", family=f.__name__[2:], problem=b, clean=c, why=why, kw=kw))
    return out
if __name__ == "__main__":
    for j in jobs("dev")[::2]: print(j["problem"], "\n  ->", j["why"], j["kw"], "\n")
    J = jobs("test"); print(len(J), len({x["problem"] for x in J}))
