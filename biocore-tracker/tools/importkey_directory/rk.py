"""Reader kit for round 56 (importkey.com). One place for the access rules of the two readers.

Rules that this file holds:
  - one reader at a time (lock file)
  - a stop that stays between processes (file importkey.STOP; the operator deletes it after a later scheduled poll
    shows that the host answers)
  - no request in the window of the scheduled poll (10:05-11:12 and 22:05-23:12 UTC)
  - one try for each address, also in a later run (journal tried_addresses.txt, written BEFORE the request)
  - 3.5 s or more between the end of a request and the next request, also across processes (file importkey.last)
  - a limit for the count of requests of one run, and a time limit
Start the readers as: python3 -I -B <script> ...
"""
import datetime as dt
import fcntl
import os
import sys
import time

BASE = "/tmp/claude-0/s/702405430426/scratchpad/round56"
LOCK = os.path.join(BASE, "importkey.lock")
STOPF = os.path.join(BASE, "importkey.STOP")
LASTF = os.path.join(BASE, "importkey.last")
TRIED = os.path.join(BASE, "tried_addresses.txt")
LOG = os.path.join(BASE, "requests.log")
GAP = 4.0                # the user agent text says "1 request each 4 s": the gap must not be shorter
MAX_REQUEST = 135.0      # longest time of one request of a reader that uses this kit (curl -m 120 in sm_fetch.py), with a margin
MISSING_MAX = 10         # HTTP 404/410 answers in sequence that stop the run
HEALTH = "/home/user/bwebsite/biocore-tracker/data/health.json"
BLOCK_TEXTS = (b"just a moment...", b"verifying your connection", b"cf-mitigated", b"attention required! | cloudflare",
               b"enable javascript and cookies to continue", b"captcha", b"access denied")      # as BLOCK_MARKERS of tracker.py
REST_5XX = 60.0          # rest after one server fault (HTTP 5xx)
UA = "biocore-tracker/1.0 (automated hobby script; one-time directory read, 1 request each 4 s)"
POLLS = (10 * 60 + 17, 22 * 60 + 17)


def now():
    return dt.datetime.now(dt.timezone.utc)


def stamp():
    return now().strftime("%Y-%m-%dT%H:%M:%SZ")


def poll_blocked():
    """True if the last scheduled poll recorded a refusal of importkey.com (data/health.json of the tracker)."""
    try:
        import json
        return json.load(open(HEALTH)).get("importkey_companies", {}).get("status") == "blocked"
    except Exception:
        return False


def in_poll_window(n):
    m = n.hour * 60 + n.minute
    return any(a - 12 <= m < a + 55 for a in POLLS)


class Reader:
    def __init__(self, deadline_text, max_requests):
        self.deadline = dt.datetime.strptime(deadline_text, "%Y-%m-%dT%H:%MZ").replace(tzinfo=dt.timezone.utc)
        self.max = int(max_requests)
        if self.max < 1 or self.max > 2500:
            print("STOP: the limit for the count of requests must be 1 to 2500"); sys.exit(2)
        if os.path.exists(STOPF):
            print("STOP file exists, no request:", open(STOPF).read().strip()[:300]); sys.exit(3)
        if poll_blocked():
            print("STOP: the last scheduled poll recorded a refusal of importkey.com (health.json), no request"); sys.exit(3)
        self.lk = open(LOCK, "a")
        try:
            fcntl.flock(self.lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            print("STOP: a different reader runs (lock), no request"); sys.exit(4)
        self.tried = set()
        tail = b"\n"
        if os.path.exists(TRIED):
            data = open(TRIED, "rb").read()
            tail = data[-1:] or b"\n"
            self.tried = {l.strip() for l in data.decode("utf-8", "replace").splitlines() if l.strip()}
        self.jf = open(TRIED, "a")
        if tail != b"\n":                # the last line has no line end (an edit by hand): do not join the next address to it
            self.jf.write("\n"); self.jf.flush(); os.fsync(self.jf.fileno())
        self.miss_run = 0
        self.log = open(LOG, "a")
        self.n = 0
        self.last_5xx_at = -10 ** 9      # value of self.n at the last server fault

    def why_not(self):
        """Empty text = a request is permitted now. If not: the cause.
        Waits for the gap FIRST: the answer is for the time at which the request starts."""
        if os.path.exists(STOPF):
            return "stop file"
        if self.n >= self.max:
            return "limit for the count of requests"
        if now() >= self.deadline:
            return "time limit"
        self._wait_gap()
        n = now()
        if os.path.exists(STOPF):
            return "stop file"
        if n >= self.deadline:
            return "time limit"
        if in_poll_window(n):
            return "poll window"
        return ""

    def _wait_gap(self):
        try:
            last = float(open(LASTF).read().strip())
        except Exception:
            last = time.time()            # no record: wait one full gap (one time: the record is written now)
            self._touch(last)
        wait = GAP - (time.time() - last)
        if wait > 0:
            time.sleep(min(wait, GAP + MAX_REQUEST))

    def before(self, url):
        """Call directly before the one request for url. Waits for the gap, then writes the journal."""
        if url in self.tried:
            raise RuntimeError("second request for one address: " + url)
        self._wait_gap()                  # no wait if why_not() ran directly before
        self.jf.write(url + "\n"); self.jf.flush(); os.fsync(self.jf.fileno())
        self.tried.add(url)
        self.n += 1
        # A reader that dies in the request leaves this value: the next reader waits until the request cannot be in flight.
        self._touch(time.time() + MAX_REQUEST)

    def after(self, url, status):
        self._touch()
        self.miss_run = self.miss_run + 1 if str(status) in ("404", "410") else 0
        self.log.write("%s GET %s -> %s\n" % (stamp(), url, status)); self.log.flush()

    def _touch(self, t=None):
        with open(LASTF, "w") as f:
            f.write("%.3f" % (t or time.time()))

    def many_missing(self, url):
        """Call after the row or the page of the address is saved. HTTP 404/410 for MISSING_MAX addresses in sequence: stop."""
        if self.miss_run >= MISSING_MAX:
            self.stop_host(url, "%d answers HTTP 404/410 in sequence (possible soft block)" % self.miss_run)

    def end(self, why):
        """Exit code of a run that ended with no host stop. 0 = the full list was read."""
        sys.exit(3 if why == "stop file" else 5 if why else 0)

    def server_fault(self, url, status):
        """HTTP 5xx: no second try for the address. One fault: rest, then go on. A second fault in the next 20 requests: stop."""
        if self.n - self.last_5xx_at <= 20:
            self.stop_host(url, "HTTP %s, the second server fault in 20 requests" % status)
        self.last_5xx_at = self.n
        print("server fault HTTP %s for %s (no second try); rest %d s" % (status, url, REST_5XX), flush=True)
        time.sleep(REST_5XX)
        self._touch()

    def stop_host(self, url, cause):
        with open(STOPF, "w") as f:
            f.write("%s | %s | %s\n" % (stamp(), url, cause))
        print("STOP host: %s | %s (stop file written; no more request)" % (cause, url), flush=True)
        sys.exit(3)
