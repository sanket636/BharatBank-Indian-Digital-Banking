import React, { useEffect, useRef, useState } from "react";

import {
  Landmark,
  Wallet,
  ArrowUpRight,
  ShieldCheck,
  Plus,
  RefreshCw,
  LogOut,
  Activity,
  CreditCard,
  CircleAlert,
  History,
  User,
  LayoutDashboard,
  Menu,
  X,
  CheckCircle,
} from "lucide-react";

import api from "./api";

const money = (value) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
  }).format(Number(value || 0));

export default function App() {
  const [token, setToken] = useState(localStorage.getItem("access"));
  const [authMode, setAuthMode] = useState("login");

  const [auth, setAuth] = useState({
    username: "",
    first_name: "",
    email: "",
    password: "",
  });

  const [data, setData] = useState(null);
  const [beneficiaries, setBeneficiaries] = useState([]);
  const [transactions, setTransactions] = useState([]);

  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  const [activePage, setActivePage] = useState("overview");
  const [mobileMenu, setMobileMenu] = useState(false);

  const transferRequestRef = useRef({
    fingerprint: null,
    key: null,
  });

  const transferInFlightRef = useRef(false);

  const [beneficiary, setBeneficiary] = useState({
    name: "",
    account_number: "",
    ifsc_code: "",
    upi_id: "",
  });

  const [transfer, setTransfer] = useState({
    from_account: "",
    beneficiary_id: "",
    amount: "",
    rail: "UPI",
    note: "",
  });

  // LOGOUT
  function logout() {
    localStorage.removeItem("access");
    localStorage.removeItem("refresh");

    setToken(null);
    setData(null);
    setBeneficiaries([]);
    setTransactions([]);
    setActivePage("overview");

    transferRequestRef.current = {
      fingerprint: null,
      key: null,
    };

    transferInFlightRef.current = false;
    setMessage("");
  }

  // LOAD DASHBOARD DATA
  async function load() {
    try {
      const [d, b, t] = await Promise.all([
        api.get("/dashboard/"),
        api.get("/beneficiaries/"),
        api.get("/transactions/"),
      ]);

      setData(d.data);
      setBeneficiaries(b.data);
      setTransactions(t.data);

      if (!transfer.from_account && d.data.accounts?.length) {
        setTransfer((v) => ({
          ...v,
          from_account: d.data.accounts[0].account_number,
        }));
      }
    } catch (e) {
      if (e.response?.status === 401) {
        logout();
      } else {
        setMessage(
          JSON.stringify(
            e.response?.data || "Could not load banking data."
          )
        );
      }
    }
  }

  useEffect(() => {
    if (token) {
      load();
    }
  }, [token]);

  // AUTHENTICATION
  async function authenticate(e) {
    e.preventDefault();

    setBusy(true);
    setMessage("");

    try {
      if (authMode === "register") {
        await api.post("/auth/register/", auth);
      }

      const res = await api.post("/auth/token/", {
        username: auth.username,
        password: auth.password,
      });

      localStorage.setItem("access", res.data.access);
      localStorage.setItem("refresh", res.data.refresh);

      setToken(res.data.access);
      setMessage("Welcome to BharatBank demo.");
    } catch (e) {
      setMessage(
        JSON.stringify(
          e.response?.data || "Authentication failed."
        )
      );
    } finally {
      setBusy(false);
    }
  }

  // ADD BENEFICIARY
  async function addBeneficiary(e) {
    e.preventDefault();

    setBusy(true);
    setMessage("");

    try {
      await api.post("/beneficiaries/", beneficiary);

      setBeneficiary({
        name: "",
        account_number: "",
        ifsc_code: "",
        upi_id: "",
      });

      setMessage("Beneficiary added successfully.");

      await load();
    } catch (e) {
      setMessage(
        JSON.stringify(
          e.response?.data || "Could not add beneficiary."
        )
      );
    } finally {
      setBusy(false);
    }
  }

  // SEND TRANSFER WITH IDEMPOTENCY PROTECTION
  async function sendTransfer(e) {
    e.preventDefault();

    if (transferInFlightRef.current) {
      return;
    }

    transferInFlightRef.current = true;

    setBusy(true);
    setMessage("");

    const fingerprint = JSON.stringify({
      from_account: transfer.from_account,
      beneficiary_id: transfer.beneficiary_id,
      amount: transfer.amount,
      rail: transfer.rail,
      note: transfer.note,
    });

    if (
      transferRequestRef.current.fingerprint !== fingerprint
    ) {
      transferRequestRef.current = {
        fingerprint,
        key: crypto.randomUUID(),
      };
    }

    const idempotencyKey = transferRequestRef.current.key;

    try {
      const res = await api.post(
        "/transfers/",
        transfer,
        {
          headers: {
            "Idempotency-Key": idempotencyKey,
          },
        }
      );

      setMessage(
        `Transfer ${res.data.status.toLowerCase()}: ${res.data.reference}. Demo transaction recorded.`
      );

      transferRequestRef.current = {
        fingerprint: null,
        key: null,
      };

      setTransfer((v) => ({
        ...v,
        amount: "",
        note: "",
      }));

      await load();
    } catch (e) {
      setMessage(
        e.response?.data?.error ||
          JSON.stringify(
            e.response?.data || "Transfer failed."
          )
      );
    } finally {
      transferInFlightRef.current = false;
      setBusy(false);
    }
  }

  // NAVIGATION
  function navigate(page) {
    setActivePage(page);
    setMobileMenu(false);

    setTimeout(() => {
      document.getElementById(page)?.scrollIntoView({
        behavior: "smooth",
        block: "start",
      });
    }, 50);
  }

  // AUTHENTICATION SCREEN
  if (!token) {
    return (
      <main className="auth-page">
        <div className="auth-card">
          <div className="brand-mark">
            <Landmark size={25} />
          </div>

          <p className="eyebrow">DIGITAL BANKING SIMULATOR</p>

          <h1>
            Bharat<span>Bank</span>
          </h1>

          <p className="muted">
            A modern Indian banking experience, built for learning.
          </p>

          {message && <div className="notice">{message}</div>}

          <form onSubmit={authenticate} className="form-stack">
            {authMode === "register" && (
              <>
                <label>
                  Full name
                  <input
                    required
                    value={auth.first_name}
                    onChange={(e) =>
                      setAuth({
                        ...auth,
                        first_name: e.target.value,
                      })
                    }
                    placeholder="Your name"
                  />
                </label>

                <label>
                  Email
                  <input
                    type="email"
                    required
                    value={auth.email}
                    onChange={(e) =>
                      setAuth({
                        ...auth,
                        email: e.target.value,
                      })
                    }
                    placeholder="you@example.com"
                  />
                </label>
              </>
            )}

            <label>
              Username
              <input
                required
                value={auth.username}
                onChange={(e) =>
                  setAuth({
                    ...auth,
                    username: e.target.value,
                  })
                }
                placeholder="Enter username"
              />
            </label>

            <label>
              Password
              <input
                type="password"
                required
                minLength="8"
                value={auth.password}
                onChange={(e) =>
                  setAuth({
                    ...auth,
                    password: e.target.value,
                  })
                }
                placeholder="At least 8 characters"
              />
            </label>

            <button className="primary full" disabled={busy}>
              {busy
                ? "Please wait..."
                : authMode === "login"
                  ? "Sign in securely"
                  : "Create demo account"}
            </button>
          </form>

          <button
            className="text-button"
            onClick={() => {
              setAuthMode(
                authMode === "login" ? "register" : "login"
              );
              setMessage("");
            }}
          >
            {authMode === "login"
              ? "New here? Create an account"
              : "Already registered? Sign in"}
          </button>

          <p className="fine-print">
            <ShieldCheck size={13} />
            Demo environment · No real banking network connection
          </p>
        </div>
      </main>
    );
  }

  // SIDEBAR NAVIGATION
  const navigation = [
    { id: "overview", label: "Overview", icon: LayoutDashboard },
    { id: "accounts", label: "Accounts", icon: Wallet },
    { id: "transfers", label: "Transfers", icon: ArrowUpRight },
    { id: "beneficiaries", label: "Beneficiaries", icon: CreditCard },
    { id: "history", label: "Transactions", icon: History },
  ];

  // MAIN APPLICATION
  return (
    <div className="app-shell">
      <aside
        className={`sidebar ${mobileMenu ? "mobile-open" : ""}`}
      >
        <div className="logo">
          <div className="brand-mark small">
            <Landmark size={20} />
          </div>

          <b>
            Bharat<span>Bank</span>
          </b>

          <button
            className="mobile-close"
            onClick={() => setMobileMenu(false)}
          >
            <X size={20} />
          </button>
        </div>

        <div className="side-label">WORKSPACE</div>

        {navigation.map((item) => {
          const Icon = item.icon;

          return (
            <button
              key={item.id}
              className={`nav-item ${
                activePage === item.id ? "active" : ""
              }`}
              onClick={() => navigate(item.id)}
            >
              <Icon size={17} />
              {item.label}
            </button>
          );
        })}

        <div className="side-bottom">
          <div className="secure">
            <ShieldCheck size={17} />
            <span>
              <b>Secure demo</b>
              <small>JWT protected API</small>
            </span>
          </div>

          <button className="logout" onClick={logout}>
            <LogOut size={16} />
            Sign out
          </button>
        </div>
      </aside>

      {mobileMenu && (
        <div
          className="mobile-overlay"
          onClick={() => setMobileMenu(false)}
        />
      )}

      <main className="main-content">
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="mobile-menu-button"
              onClick={() => setMobileMenu(true)}
            >
              <Menu size={21} />
            </button>

            <div>
              <p className="eyebrow">PERSONAL BANKING</p>
              <h2>
                Good day, {data?.customer_name || "Customer"} 👋
              </h2>
            </div>
          </div>

          <button
            className="icon-button"
            onClick={load}
            title="Refresh"
            disabled={busy}
          >
            <RefreshCw size={18} />
          </button>
        </header>

        {message && (
          <div className="notice">
            {message}
            <button onClick={() => setMessage("")}>×</button>
          </div>
        )}

        {/* OVERVIEW */}
        <section id="overview" className="page-section">
          <div className="demo-banner">
            <CircleAlert size={17} />
            <span>
              <b>Simulation only:</b> Transfers update this demo ledger.
              No real UPI, IMPS, NEFT or RTGS payment is made.
            </span>
          </div>

          <section className="stats-grid">
            <div className="stat-card balance-card">
              <div className="stat-top">
                <span>Total available balance</span>
                <Wallet size={19} />
              </div>

              <h2>
                {money(
                  data?.accounts?.reduce(
                    (s, a) => s + Number(a.balance),
                    0
                  )
                )}
              </h2>

              <small>
                Across {data?.account_count || 0} account(s)
              </small>
            </div>

            <div className="stat-card">
              <div className="stat-top">
                <span>Total transferred</span>
                <ArrowUpRight size={19} />
              </div>

              <h2>{money(data?.total_sent)}</h2>
              <small>Lifetime demo transfers</small>
            </div>

            <div className="stat-card">
              <div className="stat-top">
                <span>Transactions</span>
                <Activity size={19} />
              </div>

              <h2>{data?.transaction_count || 0}</h2>
              <small>Recorded transactions</small>
            </div>

            <div className="stat-card">
              <div className="stat-top">
                <span>Risk alerts</span>
                <ShieldCheck size={19} />
              </div>

              <h2>{data?.flagged_count || 0}</h2>
              <small>Demo risk rules triggered</small>
            </div>
          </section>
        </section>

        {/* ACCOUNTS */}
        <section id="accounts" className="page-section">
          <div className="panel-heading section-heading">
            <div>
              <p className="eyebrow">MY BANKING</p>
              <h3>My Accounts</h3>
            </div>
            <Wallet size={21} />
          </div>

          {(data?.accounts || []).map((account) => (
            <section
              className="account-panel"
              key={account.account_number}
            >
              <div>
                <p className="eyebrow">BANK ACCOUNT</p>

                {/* BankAccount model field is "type" */}
                <h3>{account.type} Account</h3>

                <p className="account-number">
                  {account.account_number} · IFSC {account.ifsc_code}
                </p>

                <small>
                  {account.is_active ? "Active" : "Inactive"}
                </small>
              </div>

              <div className="account-balance">
                {money(account.balance)}
                <small>Available balance</small>
              </div>
            </section>
          ))}

          {!data?.accounts?.length && (
            <p className="hint">No bank accounts available.</p>
          )}
        </section>

        {/* TRANSFERS */}
        <section id="transfers" className="page-section">
          <div className="panel">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">PAYMENTS</p>
                <h3>Make a transfer</h3>
              </div>

              <span className="pill">SIMULATED</span>
            </div>

            <form onSubmit={sendTransfer} className="form-grid">
              <label>
                From account
                <select
                  required
                  value={transfer.from_account}
                  onChange={(e) =>
                    setTransfer({
                      ...transfer,
                      from_account: e.target.value,
                    })
                  }
                >
                  <option value="">Select account</option>

                  {(data?.accounts || []).map((a) => (
                    <option
                      key={a.account_number}
                      value={a.account_number}
                    >
                      {a.account_number}
                    </option>
                  ))}
                </select>
              </label>

              <label>
                Beneficiary
                <select
                  required
                  value={transfer.beneficiary_id}
                  onChange={(e) =>
                    setTransfer({
                      ...transfer,
                      beneficiary_id: e.target.value,
                    })
                  }
                >
                  <option value="">Select beneficiary</option>

                  {beneficiaries.map((b) => (
                    <option key={b.id} value={b.id}>
                      {b.name} · {b.account_number}
                    </option>
                  ))}
                </select>
              </label>

              <label>
                Amount (INR)
                <input
                  required
                  type="number"
                  min="1"
                  step="0.01"
                  value={transfer.amount}
                  onChange={(e) =>
                    setTransfer({
                      ...transfer,
                      amount: e.target.value,
                    })
                  }
                  placeholder="e.g. 1500"
                />
              </label>

              <label>
                Payment rail
                <select
                  value={transfer.rail}
                  onChange={(e) =>
                    setTransfer({
                      ...transfer,
                      rail: e.target.value,
                    })
                  }
                >
                  <option>UPI</option>
                  <option>IMPS</option>
                  <option>NEFT</option>
                  <option>RTGS</option>
                </select>
              </label>

              <label className="wide">
                Remarks
                <input
                  maxLength="140"
                  value={transfer.note}
                  onChange={(e) =>
                    setTransfer({
                      ...transfer,
                      note: e.target.value,
                    })
                  }
                  placeholder="What's this payment for?"
                />
              </label>

              <button
                className="primary wide"
                disabled={busy || !beneficiaries.length}
              >
                {busy
                  ? "Processing..."
                  : "Review & simulate transfer"}
                <ArrowUpRight size={16} />
              </button>
            </form>

            {!beneficiaries.length && (
              <p className="hint">
                Add a beneficiary before making a transfer.
              </p>
            )}
          </div>
        </section>

        {/* BENEFICIARIES */}
        <section id="beneficiaries" className="page-section">
          <div className="panel">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">PAYEES</p>
                <h3>Add beneficiary</h3>
              </div>
              <Plus size={19} />
            </div>

            <form
              onSubmit={addBeneficiary}
              className="form-stack compact"
            >
              <label>
                Beneficiary name
                <input
                  required
                  value={beneficiary.name}
                  onChange={(e) =>
                    setBeneficiary({
                      ...beneficiary,
                      name: e.target.value,
                    })
                  }
                  placeholder="Full name"
                />
              </label>

              <label>
                Account number
                <input
                  required
                  value={beneficiary.account_number}
                  onChange={(e) =>
                    setBeneficiary({
                      ...beneficiary,
                      account_number: e.target.value,
                    })
                  }
                  placeholder="Bank account number"
                />
              </label>

              <label>
                IFSC code
                <input
                  required
                  maxLength="11"
                  value={beneficiary.ifsc_code}
                  onChange={(e) =>
                    setBeneficiary({
                      ...beneficiary,
                      ifsc_code: e.target.value.toUpperCase(),
                    })
                  }
                  placeholder="e.g. SBIN0001234"
                />
              </label>

              <label>
                UPI ID (optional)
                <input
                  value={beneficiary.upi_id}
                  onChange={(e) =>
                    setBeneficiary({
                      ...beneficiary,
                      upi_id: e.target.value,
                    })
                  }
                  placeholder="name@bank"
                />
              </label>

              <button className="secondary full" disabled={busy}>
                {busy ? "Saving..." : "Save beneficiary"}
              </button>
            </form>
          </div>

          <div className="panel">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">SAVED PAYEES</p>
                <h3>Beneficiary List</h3>
              </div>
              <User size={19} />
            </div>

            {beneficiaries.length ? (
              beneficiaries.map((b) => (
                <div className="account-panel" key={b.id}>
                  <div>
                    <h3>{b.name}</h3>
                    <p className="account-number">{b.account_number}</p>
                    <small>IFSC: {b.ifsc_code}</small>
                  </div>
                  <CheckCircle size={21} />
                </div>
              ))
            ) : (
              <p className="empty">No beneficiaries added yet.</p>
            )}
          </div>
        </section>

        {/* TRANSACTION HISTORY */}
        <section id="history" className="page-section">
          <div className="panel transactions">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">ACCOUNT ACTIVITY</p>
                <h3>Transaction History</h3>
              </div>

              <span className="muted">
                {transactions.length} records
              </span>
            </div>

            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Reference</th>
                    <th>Beneficiary</th>
                    <th>Rail</th>
                    <th>Amount</th>
                    <th>Risk</th>
                    <th>Status</th>
                    <th>Date</th>
                  </tr>
                </thead>

                <tbody>
                  {transactions.map((t) => (
                    <tr key={t.id}>
                      <td className="ref">{t.reference}</td>
                      <td>{t.beneficiary_name}</td>
                      <td>
                        <span className="rail">{t.rail}</span>
                      </td>
                      <td className="amount">{money(t.amount)}</td>
                      <td>{t.risk_score}/100</td>
                      <td>
                        <span className={`status ${t.status.toLowerCase()}`}>
                          {t.status}
                        </span>
                      </td>
                      <td>
                        {new Date(t.created_at).toLocaleString("en-IN")}
                      </td>
                    </tr>
                  ))}

                  {!transactions.length && (
                    <tr>
                      <td colSpan="7" className="empty">
                        No transactions recorded yet.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </section>

        <footer>
          © 2026 BharatBank Portfolio Project
          <span>
            Educational banking simulation · Not a real bank
          </span>
        </footer>
      </main>
    </div>
  );
}