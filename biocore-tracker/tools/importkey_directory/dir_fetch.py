#!/usr/bin/env python3
"""Read the company directory pages of importkey.com that its own site map lists (robots.txt names the site map).
Only addresses from the site map. The access rules are in rk.py (lock, stop file, poll window, one try, gap, limits).
The pages are untrusted data: this script only saves them and tests that the table is there.
Start: python3 -I -B dir_fetch.py <countries, comma separated, in the order of reading> <deadline YYYY-MM-DDTHH:MMZ> <max requests> [<letter groups, comma separated>]
The snapshot folder is pages/ (first read: 2026-12-10)."""
import gzip, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rk

PAT = re.compile(r"https://importkey\.com/companies/([a-z-]+)/([a-z0-9-]+)/([0-9]+)/page/([0-9]+)")     # use with fullmatch: "$" permits a line end


def listed():
    locs = []
    for f in ("new_directories_sitemap_directories_1.xml.gz", "new_directories_sitemap_directories_2.xml.gz"):
        t = gzip.decompress(open(os.path.join(rk.BASE, "dl", f), "rb").read()).decode("utf-8", "replace")
        locs += re.findall(r"<loc>([^<]+)</loc>", t)
    return locs


def main():
    countries = sys.argv[1].split(",")
    rd = rk.Reader(sys.argv[2], sys.argv[3])
    letters = set(sys.argv[4].split(",")) if len(sys.argv) > 4 else set()      # optional: only these letter groups
    locs = listed()
    todo = []
    for ctry in countries:
        for u in locs:
            m = PAT.fullmatch(u)
            if m and m.group(1) == ctry and (not letters or m.group(2) in letters):
                todo.append((u, "%s__%s__%s__%s.html" % m.groups()))
    done = skipped = 0; why = ""
    os.makedirs(os.path.join(rk.BASE, "pages"), exist_ok=True)
    for u, name in todo:
        path = os.path.join(rk.BASE, "pages", name)
        if u in rd.tried or os.path.exists(path):
            skipped += 1; continue
        why = rd.why_not()
        if why:
            print("STOP:", why, flush=True); break
        tmp = path + ".part"
        rd.before(u)
        r = subprocess.run(["curl", "-sS", "-m", "60", "--max-redirs", "0", "--proto", "=https", "-A", rk.UA,
                            "-o", tmp, "-w", "%{http_code}", u], capture_output=True, text=True)
        code = r.stdout.strip()
        rd.after(u, code or ("curl fault " + r.stderr.strip()[:80]))
        if r.returncode != 0:
            if os.path.exists(tmp): os.remove(tmp)
            rd.stop_host(u, "no answer (curl exit %s)" % r.returncode)
        if code.startswith("5"):
            head = b""
            if os.path.exists(tmp):
                head = open(tmp, "rb").read(20000).lower(); os.remove(tmp)
            if any(t in head for t in rk.BLOCK_TEXTS):
                rd.stop_host(u, "HTTP %s with a bot check text" % code)
            rd.server_fault(u, code); continue
        if code in ("404", "410"):
            if os.path.exists(tmp): os.remove(tmp)
            print("no page: HTTP %s for %s" % (code, u), flush=True)
            rd.many_missing(u); continue
        if code != "200":
            if os.path.exists(tmp): os.remove(tmp)
            rd.stop_host(u, "HTTP %s" % code)
        body = open(tmp, "rb").read()
        if b'class="company-table"' not in body or b"<tbody" not in body or b'<td><a href="https://importkey.com/i/' not in body:
            os.replace(tmp, path + ".odd")
            rd.stop_host(u, "HTTP 200 with no company table or no company row (possible bot check or wall)")
        os.replace(tmp, path); done += 1
        if done % 50 == 0:
            print("read", done, "skipped", skipped, "of", len(todo), flush=True)
    print("END read", done, "skipped", skipped, "listed", len(todo), flush=True)
    rd.end(why)


main()
