"""Export every configuration of the printed finger parts to STEP and count the parts in Hand 2.

SolidWorks must be running. Parts are never saved: a configuration is activated, exported, and the
previously active one restored. Documents this script opens are opened read-only and closed again.

Output: print/step/<Part> <Config>.STEP, print/bom.html, print/bom.csv
"""
import csv, html, os, sys, datetime
import pythoncom
import win32com.client as w

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAD = os.path.join(ROOT, "cad", "Hand 2", "Iteration 6")
OUT = os.path.join(ROOT, "print")
STEP = os.path.join(OUT, "step")
PARTS = ["Base", "Phalanx Proximal", "Phalanx Middle", "Phalanx Distal", "LinkPIP", "LinkDIP"]  # palm not finished
HAND = os.path.join(CAD, "Hand 2.SLDASM")
FINGER_NAMES = {"Index Ring": "Index / ring", "Middle": "Middle", "Pinky": "Pinky"}

sys.stdout.reconfigure(encoding="utf-8")
try:
    sw = w.dynamic.Dispatch(w.GetActiveObject("SldWorks.Application")._oleobj_)
except Exception:
    sys.exit("SolidWorks is not running. Open it, then run this again.")


def byref():
    return w.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)


NOTHING = w.VARIANT(pythoncom.VT_DISPATCH, None)


def open_docs():
    return {(d.GetPathName or "").lower(): d for d in (sw.GetDocuments or [])}


def get_doc(path, kind):
    """Return (doc, opened_here)."""
    d = open_docs().get(path.lower())
    if d is not None:
        return d, False
    e, wn = byref(), byref()
    d = sw.OpenDoc6(path, kind, 1 | 2, "", e, wn)  # silent, read-only
    if d is None:
        raise RuntimeError(f"could not open {path} (error {e.value})")
    return d, True


def export_parts():
    os.makedirs(STEP, exist_ok=True)
    rows, problems = [], []
    for name in PARTS:
        doc, mine = get_doc(os.path.join(CAD, name + ".SLDPRT"), 1)
        unsaved = bool(doc.GetSaveFlag) and not mine
        original = doc.ConfigurationManager.ActiveConfiguration.Name
        try:
            for cfg in list(doc.GetConfigurationNames):
                doc.ShowConfiguration2(cfg)
                if doc.ConfigurationManager.ActiveConfiguration.Name != cfg:
                    problems.append(f"{name} [{cfg}]: could not activate (is a sketch open for editing?)")
                    continue
                doc.ForceRebuild3(False)
                bodies = doc.GetBodies2(0, True) or []
                box = doc.GetPartBox(True)
                size = [abs(box[i + 3] - box[i]) * 1000 for i in range(3)]
                volume = doc.Extension.CreateMassProperty.Volume * 1e9
                file = f"{name} {cfg.replace('!', '')}.STEP"
                target = os.path.join(STEP, file)
                e, wn = byref(), byref()
                ok = doc.Extension.SaveAs3(target, 0, 1 | 2, NOTHING, NOTHING, e, wn)  # silent, copy
                if not ok or not os.path.exists(target):
                    problems.append(f"{name} [{cfg}]: STEP export failed (error {e.value})")
                    continue
                if len(bodies) != 1:
                    problems.append(f"{name} [{cfg}]: {len(bodies)} solid bodies")
                rows.append(dict(part=name, config=cfg, file=file, size=size, volume=volume, bodies=len(bodies)))
                print(f"  {file:40s} {size[0]:5.1f} x {size[1]:5.1f} x {size[2]:5.1f} mm  {volume:7.0f} mm3")
        finally:
            doc.ShowConfiguration2(original)
            if mine:
                sw.CloseDoc(doc.GetTitle)
        if unsaved:
            print(f"  ({name} is unsaved in SolidWorks; the STEP files match what is on screen)")
    return rows, problems


def count_hand():
    previous = sw.ActiveDoc
    previous = previous.GetPathName if previous else None
    hand, mine = get_doc(HAND, 2)
    try:
        comps = list(hand.GetComponents(False))
        finger_of = {}
        for c in comps:
            if "/" not in c.Name2 and c.GetPathName.lower().endswith("finger 2.sldasm") and c.GetSuppression2 != 0:
                finger_of[c.Name2] = c.ReferencedConfiguration
        counts, skipped = {}, []
        for c in comps:
            if c.GetSuppression2 == 0:
                continue
            path = c.GetPathName
            stem, ext = os.path.splitext(os.path.basename(path))
            levels = c.Name2.split("/")
            if any(l.startswith("LAWR actuator") for l in levels[:-1]):
                continue  # the actuator is bought as one unit
            if ext.lower() == ".sldasm" and not stem.startswith("LAWR"):
                continue
            finger = levels[0] if levels[0] in finger_of else None
            if finger is None:
                skipped.append(f"{c.Name2} ({stem})")
                continue
            key = (stem, c.ReferencedConfiguration)
            counts.setdefault(key, {}).setdefault(finger, 0)
            counts[key][finger] += 1
    finally:
        if mine:
            sw.CloseDoc(hand.GetTitle)
            if previous:
                sw.ActivateDoc3(previous, False, 2, byref())
    return finger_of, counts, skipped


def hardware_name(stem, cfg):
    if stem.startswith("LAWR"):
        return f"LA-WR mini linear actuator, {cfg} ({cfg[1:]} mm stroke)"
    if "socket head cap" in stem:
        return "Socket head cap screw " + cfg.replace("AS 1420 - ", "").replace("-N", "")
    if "button head" in stem:
        return "Button head screw " + cfg.replace("B18.3.4M - ", "M").replace(" SBHCS --N", "")
    if "nut" in stem:
        return "Prevailing torque hex nut, M3"
    return f"{stem} [{cfg}]"


def write_bom(rows, finger_of, counts, skipped, problems):
    # columns: one per finger instance, ordered as the assembly lists them
    order = sorted(finger_of, key=lambda n: int(n.rsplit("-", 1)[1]))
    seen, cols = {}, []
    for n in order:
        label = FINGER_NAMES.get(finger_of[n], finger_of[n])
        total = sum(finger_of[m] == finger_of[n] for m in order)
        seen[label] = seen.get(label, 0) + 1
        cols.append((n, f"{label} {seen[label]}" if total > 1 else label))

    def line(item, key, source):
        per = [counts.get(key, {}).get(n, 0) for n, _ in cols]
        return [item, source, *per, sum(per)]

    by_key = {(r["part"], r["config"]): r for r in rows}
    printed = [line(r["file"], k, "print, PA6") for k, r in by_key.items() if k in counts]
    unused = [r["file"] for k, r in by_key.items() if k not in counts]
    bought = [line(hardware_name(*k), k, "buy") for k in sorted(counts) if k[0] not in PARTS]
    pins = ["Link pin, 1.0 mm wire (not modelled; 1.5 mm dowel planned)", "buy / cut", *[4] * len(cols), 4 * len(cols)]
    table = printed + bought + [pins]
    header = ["Item", "Source", *[c for _, c in cols], "Total"]

    with open(os.path.join(OUT, "bom.csv"), "w", newline="", encoding="utf-8-sig") as f:
        wr = csv.writer(f)
        wr.writerow(header)
        wr.writerows(table)

    def tr(cells, tag="td"):
        return "<tr>" + "".join(
            f'<{tag}{" class=n" if i >= 2 else ""}>{html.escape(str(c))}</{tag}>' for i, c in enumerate(cells)) + "</tr>"

    def group(title, body):
        return f'<tr><th colspan="{len(header)}">{title}</th></tr>' + "".join(tr(r) for r in body)

    n_printed = sum(r[-1] for r in printed)
    notes = [f"Not used by any finger (exported anyway): {', '.join(unused)}."] if unused else []
    if skipped:
        notes.append("In the hand assembly outside the four fingers, not counted: " + ", ".join(skipped) + ".")
    notes += problems
    page = f"""<!doctype html><meta charset="utf-8"><title>Gundam Hand BOM</title>
<style>body{{font:15px/1.5 "Segoe UI",sans-serif;margin:24px;color:#1b1b1f;background:#fff}}
table{{border-collapse:collapse}}th,td{{border:1px solid #d4d4ce;padding:5px 10px;text-align:left}}
th{{background:#fbeef3}}.n{{text-align:right}}li{{color:#5d5d67}}</style>
<h1>Gundam Hand: four fingers</h1>
<p>Counted from Hand 2.SLDASM on {datetime.date.today():%d %b %Y}. {n_printed} printed pieces in {len(printed)} different files. Palm and thumb not included.</p>
<table>{tr(header, "th")}{group("Printed (print/step)", printed)}{group("Hardware", bought + [pins])}</table>
<ul>{"".join(f"<li>{html.escape(n)}</li>" for n in notes)}</ul>"""
    with open(os.path.join(OUT, "bom.html"), "w", encoding="utf-8") as f:
        f.write(page)
    print()
    for r in [header] + table:
        print(" | ".join(str(c) for c in r))
    for n in notes:
        print("note:", n)


if __name__ == "__main__":
    print("Exporting STEP files:")
    rows, problems = export_parts()
    finger_of, counts, skipped = count_hand()
    write_bom(rows, finger_of, counts, skipped, problems)
    print("\nDone:", OUT)
