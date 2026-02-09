import random
import secrets
import hashlib
from getpass import getpass
from collections import deque

# Color constants
BOLD = "\033[1m"
CYAN = "\033[96m"
YELLOW = "\033[93m"
GREEN = "\033[92m"
RED = "\033[91m"
RESET = "\033[0m"


# --- CORE CLASSES AND DATA MODELING ---
# Doubly Linked List Node for available seats
class DNode:
    def __init__(self, s):
        self.s = s
        self.p = None
        self.n = None

# Doubly Linked List to manage available seats (LIFO - latest added on top)
class DLL:
    def __init__(self):
        self.h = None
        self.sz = 0

    def add(self, s):
        new = DNode(s)
        new.n = self.h
        if self.h:
            self.h.p = new
        self.h = new
        self.sz += 1

    def rem(self):
        if not self.h:
            return None
        s = self.h.s
        self.h = self.h.n
        if self.h:
            self.h.p = None
        self.sz -= 1
        return s

# Singly Linked List Node for waiting list
class SNode:
    def __init__(self, p):
        self.p = p
        self.n = None

# Singly Linked List for waiting list (FIFO)
class SLL:
    def __init__(self):
        self.h = None

    def enq(self, p):
        new = SNode(p)
        if not self.h:
            self.h = new
            return
        c = self.h
        while c.n:
            c = c.n
        c.n = new

    def deq(self):
        if not self.h:
            return None
        p = self.h.p
        self.h = self.h.n
        return p

# Queue using deque for RAC (limited to 2)
class Q:
    def __init__(self):
        self.d = deque()

    def enq(self, i):
        self.d.append(i)

    def deq(self):
        return self.d.popleft() if self.d else None

    def empty(self):
        return len(self.d) == 0

# Stack for undo cancellation
class Stk:
    def __init__(self):
        self.d = []

    def push(self, i):
        self.d.append(i)

    def pop(self):
        return self.d.pop() if self.d else None

# BST Node (for potential fast PNR search/sorting)
class BSTNode:
    def __init__(self, p):
        self.p = p
        self.l = None
        self.r = None

# Binary Search Tree to store all PNRs
class BST:
    def __init__(self):
        self.rt = None

    def ins(self, p):
        def _ins(nd, p):
            if not nd:
                return BSTNode(p)
            if p < nd.p:
                nd.l = _ins(nd.l, p)
            else:
                nd.r = _ins(nd.r, p)
            return nd
        self.rt = _ins(self.rt, p)


# --- ROUTE REPRESENTATION ---
# Simple directed graph for train routes
class G:
    def __init__(self):
        self.g = {}

    def add_r(self, fr, to):
        if fr not in self.g:
            self.g[fr] = []
        self.g[fr].append(to)

    def disp(self):
        print(f"\n{YELLOW}Available Train Routes:{RESET}")
        print("-" * 40)
        for st, dest in self.g.items():
            print(f"{st} → {', '.join(dest)}")
        if not self.g:
            print(f"{RED}No routes defined yet.{RESET}")


# --- DATA STRUCTURE INTEGRATION ---
# Central system class holding all data structures and initial setup
class Sys:
    def __init__(self):
        self.avl = DLL()      # Available seats
        self.rac = Q()        # RAC queue
        self.wl = SLL()       # Waiting list
        self.canc = Stk()     # Undo stack
        self.psg = {}         # Passenger details by PNR
        self.tok = {}         # PNR → secure token
        self.creq = []        # Pending cancellation requests
        self.bst = BST()      # PNR BST
        self.rg = G()         # Route graph

        for s in range(1, 11):
            self.avl.add(s)

        self.rl = [
            {"fr": "Islamabad", "to": "Rawalpindi", "tn": "101", "nm": "Islamabad Express"},
            {"fr": "Rawalpindi", "to": "Lahore", "tn": "102", "nm": "Khyber Mail"},
            {"fr": "Lahore", "to": "Multan", "tn": "103", "nm": "Shalimar Express"},
            {"fr": "Multan", "to": "Karachi", "tn": "104", "nm": "Karachi Express"}
        ]

        for r in self.rl:
            self.rg.add_r(r["fr"], r["to"])

        self.tm = {"1": "Morning (08:00)", "2": "Midday (14:00)", "3": "Night (20:00)"}

sys = Sys()


# --- SYSTEM INTEGRITY & ACCESS CONTROL ---
# --- ADMIN AUTHENTICATION ---
AU = "moa"
APH = hashlib.sha256("a4M!n.7".encode()).hexdigest()

# --- PASSENGER AUTHENTICATION (PNR + TOKEN) ---
# Generate unique PNR
def gen_pnr():
    return "PKR" + str(random.randint(100000, 999999))

# Generate and store secure token for a PNR
def gen_tok(p):
    t = secrets.token_hex(4).upper() + p[-3:]
    sys.tok[p] = t
    return t

# Validate PNR + Token pair
def val_log(p, t):
    return p in sys.tok and sys.tok[p] == t

# Validate admin credentials
def adm_log(u, pw):
    h = hashlib.sha256(pw.encode()).hexdigest()
    return u == AU and h == APH

# --- TICKET BOOKING PROCESS ---
# Main booking logic with seat/RAC/waiting allocation
def book(nm, ag, gn, bp, ti):
    p = gen_pnr()
    st = "WAITING"
    seat = None
    berth = None

    if sys.avl.sz > 0:
        seat = sys.avl.rem()
        st = "CONFIRMED"
        berth = bp if bp != "Any" else "Lower"
    elif len(sys.rac.d) < 2:
        sys.rac.enq(p)
        st = "RAC"
        berth = "Side Lower (Shared)"
    else:
        sys.wl.enq(p)

    tkt = {
        "p": p,
        "nm": nm,
        "ag": ag,
        "gn": gn,
        "bp": bp,
        "st": st,
        "seat": seat,
        "berth": berth,
        "tn": ti["tn"],
        "nm_train": ti["nm"],
        "fr": ti["fr"],
        "to": ti["to"],
        "tm": ti["tm"]
    }
    sys.psg[p] = tkt
    sys.bst.ins(p)
    return tkt

# Submit cancellation request (passenger side)
def req_canc(p):
    if (p in sys.psg and
        sys.psg[p]["st"] != "CANCELLED" and
        p not in sys.creq):
        sys.creq.append(p)
        return True
    return False


# --- CANCELLATION & UNDO MECHANISM ---
# Promote passengers from RAC → Confirmed and Waiting → RAC
def upg():
    while sys.avl.sz > 0 and not sys.rac.empty():
        rp = sys.rac.deq()
        s = sys.avl.rem()
        sys.psg[rp]["st"] = "CONFIRMED"
        sys.psg[rp]["seat"] = s
        sys.psg[rp]["berth"] = "Lower"

    while len(sys.rac.d) < 2 and sys.wl.h:
        wp = sys.wl.deq()
        sys.rac.enq(wp)
        sys.psg[wp]["st"] = "RAC"
        sys.psg[wp]["berth"] = "Side Lower (Shared)"

# Approve cancellation (admin side) and trigger upgrades
def app_canc(p):
    if p not in sys.creq or p not in sys.psg:
        return False
    t = sys.psg[p]
    old_st = t["st"]
    old_s = t.get("seat")
    t["st"] = "CANCELLED"
    sys.creq.remove(p)
    sys.canc.push((p, old_st, old_s))

    if old_st == "CONFIRMED" and old_s is not None:
        sys.avl.add(old_s)
    elif old_st == "RAC":
        sys.rac.deq()

    upg()
    return True

# Undo the most recent cancellation
def undo():
    if not sys.canc.d:
        return None
    p, old_st, old_s = sys.canc.pop()
    if p in sys.psg:
        sys.psg[p]["st"] = old_st
        if old_st == "CONFIRMED" and old_s is not None:
            sys.avl.rem()
        elif old_st == "RAC":
            sys.rac.d.insert(0, p)
        return p
    return None


# --- SEARCHING, SORTING & CHART GENERATION ---
# Generate and display confirmed passenger chart sorted by seat number
def gen_ch():
    conf = [pg for pg in sys.psg.values() if pg["st"] == "CONFIRMED"]
    conf.sort(key=lambda x: x.get("seat", 0))
    print(f"\n{YELLOW}=== Passenger Chart (Confirmed Berths) ==={RESET}")
    print("-" * 80)
    for pg in conf:
        print(f"Seat {pg['seat']:2d} | {pg['nm']:20s} | Age: {pg['ag']:2d} | "
            f"{pg['gn']} | Train: {pg['nm_train']} | {pg['fr']} → {pg['to']} | {pg['tm']}")
    if not conf:
        print(f"{RED}No confirmed passengers yet.{RESET}")


# MENUS
# Passenger Portal Menu - Handles booking, login, and cancellation requests
def psg_menu():
    while True:
        print(f"\n{CYAN}=== PASSENGER PORTAL ==={RESET}")
        print("1. Book New Ticket")
        print("2. Login with PNR & Token")
        print("3. Request Ticket Cancellation")
        print("0. Back to Main Menu")
        ch = input("Enter choice: ")

        if ch == "1":
            print(f"\n{YELLOW}Available Train Routes:{RESET}")
            print("-" * 60)
            for i, r in enumerate(sys.rl, 1):
                print(f"{i}. {r['tn']} - {r['nm']} "
                    f"({r['fr']} → {r['to']})")

            try:
                ri = int(input("\nSelect route number: ")) - 1
                if ri < 0 or ri >= len(sys.rl):
                    print(f"{RED}Invalid route selection.{RESET}")
                    continue
                sr = sys.rl[ri]
            except ValueError:
                print(f"{RED}Please enter a valid number.{RESET}")
                continue

            print(f"\n{YELLOW}Available Timings:{RESET}")
            for k, v in sys.tm.items():
                print(f"{k}. {v}")
            tc = input("Select timing (1/2/3): ").strip()
            if tc not in sys.tm:
                print(f"{RED}Invalid timing choice.{RESET}")
                continue
            st = sys.tm[tc]

            print(f"\n{YELLOW}--- Enter Passenger Details ---{RESET}")
            nm = input("Name: ")
            if not nm:
                print(f"{RED}Name cannot be empty.{RESET}")
                continue
            try:
                ag = int(input("Age: "))
            except ValueError:
                print(f"{RED}Invalid age. Please enter a number.{RESET}")
                continue
            gn = input("Gender (M/F): ").upper()
            if gn not in ["M", "F"]:
                print(f"{RED}Gender must be M or F.{RESET}")
                continue
            bp = input("Berth Preference (Lower/Middle/Upper/Any): ").title()

            ti = {
                "tn": sr["tn"],
                "nm": sr["nm"],
                "fr": sr["fr"],
                "to": sr["to"],
                "tm": st
            }

            tkt = book(nm, ag, gn, bp, ti)
            tok = gen_tok(tkt["p"])

            print(f"\n{GREEN}Booking Successful!{RESET}")
            print("--------------------------------------------------------------------------")
            print(f"PNR          : {tkt['p']}")
            print(f"Train        : {tkt['nm_train']} ({tkt['fr']} → {tkt['to']})")
            print(f"Timing       : {tkt['tm']}")
            print(f"Status       : {tkt['st']}")
            print("**************************************************************************")
            if tkt['seat']:
                print(f"Seat/Berth   : {tkt['seat']} ({tkt['berth']})")
            print(f"Secure Token : {tok} ← Keep this safe!")
            print("--------------------------------------------------------------------------")

        elif ch == "2":
            if not sys.psg:
                print(f"{RED}No bookings exist yet. Please book a ticket first.{RESET}")
                continue
            p = input("Enter PNR: ")
            tok = getpass("Enter Token: ")
            if val_log(p, tok):
                t = sys.psg[p]
                print(f"\n{GREEN}{BOLD}Welcome, {t['nm']}!{RESET}")
                print(f"PNR      : {p}")
                print(f"Train    : {t['nm_train']} ({t['fr']} → {t['to']})")
                print(f"Timing   : {t['tm']}")
                print(f"Status   : {t['st']}")
                if t['seat']:
                    print(f"Seat     : {t['seat']} | Berth: {t['berth']}")
            else:
                print(f"{RED}Invalid PNR or Token.{RESET}")

        elif ch == "3":
            if not sys.psg:
                print(f"{RED}No bookings available to cancel.{RESET}")
                continue
            p = input("Enter PNR for cancellation request: ")
            if req_canc(p):
                print(f"{GREEN}Cancellation request submitted successfully.{RESET}")
                print("(Admin will review it shortly.)")
            else:
                print(f"{RED}Invalid PNR, already cancelled, or request already sent.{RESET}")

        elif ch == "GTA-6":
            print(f"{GREEN}\n--- Admin Access Activated ---{RESET}")
            u = input("Admin Username: ")
            pw = getpass("Password: ")
            if adm_log(u, pw):
                print(f"{GREEN}Admin access granted.{RESET}")
                adm_menu()
            else:
                print(f"{RED}Invalid credentials.{RESET}")

        elif ch == "0":
            break
        else:
            print(f"{RED}Invalid choice. Please try again.{RESET}")

# Admin Dashboard Menu - Manage cancellations, chart, routes, and undo operations
def adm_menu():
    while True:
        print(f"\n{CYAN}=== ADMIN DASHBOARD ==={RESET}")
        print("1. View Pending Cancellation Requests")
        print("2. Approve Cancellation")
        print("3. Undo Last Cancellation")
        print("4. Generate Passenger Chart")
        print("5. View Train Routes")
        print("0. Logout")
        ch = input("Enter choice: ").strip()

        if ch == "1":
            if sys.creq:
                print("\nPending Cancellation Requests:")
                print("-" * 50)
                for i, p in enumerate(sys.creq, 1):
                    t = sys.psg.get(p)
                    if t:
                        print(f"{i}. PNR: {p} | Name: {t['nm']} | Status: {t['st']} | "
                            f"Train: {t['nm_train']} ({t['fr']} → {t['to']})")
            else:
                print(f"{YELLOW}No pending cancellation requests.{RESET}")

        elif ch == "2":
            if not sys.creq:
                print(f"{RED}No pending cancellation requests to approve.{RESET}")
                continue
            p = input("Enter PNR to approve cancellation: ")
            if app_canc(p):
                print(f"{GREEN}Cancellation approved for PNR: {p}{RESET}")
                print("Automatic upgradation completed.")
            else:
                print(f"{RED}Invalid PNR or not in pending requests.{RESET}")

        elif ch == "3":
            res = undo()
            if res:
                print(f"{GREEN}Undo successful! Ticket restored for PNR: {res}{RESET}")
            else:
                print(f"{RED}No previous cancellation to undo.{RESET}")

        elif ch == "4":
            gen_ch()

        elif ch == "5":
            sys.rg.disp()

        elif ch == "0":
            print(f"{GREEN}Admin logged out successfully.{RESET}")
            break

        else:
            print(f"{RED}Invalid choice. Please try again.{RESET}")

# Main System Menu - Entry point for passengers and admin
def main():
    print(f"\n{CYAN}════════════════════════════════════════════{RESET}")
    print(f"{BOLD}{YELLOW}   WELCOME TO RAILWAY RESERVATION SYSTEM   {RESET}")
    print(f"{CYAN}════════════════════════════════════════════{RESET}")

    while True:
        print(f"\n{CYAN}========== MAIN MENU =========={RESET}")
        print("1. Passenger Portal")
        print("2. Admin Login")
        print("0. Exit System")
        try:
            ch = int(input("Enter your choice: "))
        except ValueError:
            print(f"{RED}Invalid option. Please enter 1, 2, or 0.{RESET}")
            continue

        if ch == 1:
            psg_menu()
        elif ch == 2:
            u = input("Admin Username: ")
            pw = getpass("Password: ")
            if adm_log(u, pw):
                print(f"{GREEN}Admin access granted.{RESET}")
                adm_menu()
            else:
                print(f"{RED}Invalid credentials.{RESET}")
        elif ch == 0:
            print(f"\n{CYAN}════════════════════════════════════════════{RESET}")
            print(f"{BOLD}{YELLOW}      THANK YOU FOR USING OUR SERVICE!     {RESET}")
            print(f"{CYAN}════════════════════════════════════════════{RESET}")
            break
        else:
            print(f"{RED}Invalid option. Please choose 1, 2, or 0.{RESET}")

if __name__ == "__main__":
    main()