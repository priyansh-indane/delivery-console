import { useEffect, useState } from "react";
import { api } from "./api";
import Header from "./Header";

const LABEL = {
  placed: "Placed",
  accepted: "Accepted",
  rider_assigned: "Go to store",
  picked_up: "Out for delivery",
  delivered: "Delivered",
  cancelled: "Cancelled",
};

export default function Rider() {
  const [me, setMe] = useState(null);
  const [orders, setOrders] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    const load = () =>
      Promise.all([api("/riders/me"), api("/orders?limit=100")])
        .then(([m, o]) => { setMe(m); setOrders(o); setError(""); })
        .catch((e) => setError(e.message));
    load();
    const t = setInterval(load, 2000);
    return () => clearInterval(t);
  }, []);

  const past = orders.filter((o) => o.status === "delivered" || o.status === "cancelled");

  return (
    <>
      <Header title="Rider" />
      {error && <div className="error banner">{error}</div>}
      <main className="rider">
        {me && (
          <div className="panel">
            <h3>{me.name}</h3>
            <div className="muted">Position: {me.lat.toFixed(5)}, {me.lng.toFixed(5)}</div>
            <div className="muted">Active orders: {me.active_orders.length} / 2</div>
          </div>
        )}

        <h3>Current orders</h3>
        {me && me.active_orders.length === 0 && <div className="muted">No active orders right now.</div>}
        {me?.active_orders.map((o) => (
          <div key={o.id} className="card">
            <b>#{o.id}</b> <span className={`tag tag-${o.status}`}>{LABEL[o.status]}</span>
            <div>Pick up: {o.store.name}</div>
            <div>Deliver to: {o.customer_name} ({o.customer_lat.toFixed(4)}, {o.customer_lng.toFixed(4)})</div>
            <div className="muted">₹{o.amount}</div>
          </div>
        ))}

        <h3>History</h3>
        {past.length === 0 && <div className="muted">Nothing yet.</div>}
        {past.slice(0, 20).map((o) => (
          <div key={o.id} className="card">
            <b>#{o.id}</b> <span className={`tag tag-${o.status}`}>{LABEL[o.status]}</span>
            <div className="muted">{o.store.name} → {o.customer_name} · ₹{o.amount}</div>
          </div>
        ))}
      </main>
    </>
  );
}