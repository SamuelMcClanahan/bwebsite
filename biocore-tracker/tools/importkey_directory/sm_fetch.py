#!/usr/bin/env python3
"""Read site map files of importkey.com. An address is permitted only if robots.txt names it (Sitemap line) or a saved
site map index in dl/ lists it (<loc>). Host: importkey.com only. The access rules are in rk.py.
Start: python3 -I -B sm_fetch.py <deadline YYYY-MM-DDTHH:MMZ> <max requests> <address> [<address> ...]
The files are untrusted data: this script only saves them in dl/."""
import os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rk

OKPAT = re.compile(r"https://importkey\.com/[A-Za-z0-9_./-]{1,200}\.xml(\.gz)?")      # use with fullmatch


def published():
    dl = os.path.join(rk.BASE, "dl")
    pub = set(re.findall(r"(?im)^Sitemap:\s*(\S+)\s*$", open(os.path.join(dl, "robots.txt"), encoding="utf-8", errors="replace").read()))
    for f in os.listdir(dl):
        if f.endswith(".xml"):
            t = open(os.path.join(dl, f), encoding="utf-8", errors="replace").read()
            if "<sitemapindex" in t:
                pub |= set(re.findall(r"<loc>([^<]+)</loc>", t))
    return pub


def main():
    rd = rk.Reader(sys.argv[1], sys.argv[2])
    pub = published()
    done = 0; why = ""
    for u in sys.argv[3:]:
        if u not in pub or not OKPAT.fullmatch(u) or ".." in u:
            print("not a published site map address, no request:", u); continue
        name = u.split("importkey.com/", 1)[1].replace("/", "_")
        path = os.path.join(rk.BASE, "dl", name)
        if u in rd.tried or os.path.exists(path):
            print("already read:", u); continue
        why = rd.why_not()
        if why:
            print("STOP:", why, flush=True); break
        tmp = path + ".part"
        rd.before(u)
        r = subprocess.run(["curl", "-sS", "-m", "120", "--max-redirs", "0", "--proto", "=https", "--max-filesize", "80000000", "-A", rk.UA,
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
            print("no file: HTTP %s for %s" % (code, u), flush=True)
            rd.many_missing(u); continue
        if code != "200":
            if os.path.exists(tmp): os.remove(tmp)
            rd.stop_host(u, "HTTP %s" % code)
        head = open(tmp, "rb").read(600)
        if not (head[:2] == b"\x1f\x8b" or b"<?xml" in head or b"<urlset" in head or b"<sitemapindex" in head):
            os.replace(tmp, path + ".odd")
            rd.stop_host(u, "HTTP 200 but not a site map file (possible bot check or wall)")
        os.replace(tmp, path); done += 1
        print("saved", name, os.path.getsize(path), flush=True)
    print("END read", done, flush=True)
    rd.end(why)


main()
