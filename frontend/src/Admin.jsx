import { useCallback, useEffect, useState } from "react";
import { MapContainer, TileLayer, CircleMarker, Polyline, Tooltip } from "react-leaflet";
import { api } from "./api";
import Header from "./Header";

const COLUMNS = ["placed", "accepted", "rider_assigned", "picked_up", "delivered", "cancelled"];
const LABEL = {
  placed: "Placed",
  accepted: "Accepted",
  rider_assigned: "Rider assigned",
  picked_up: "Picked up",
  delivered: "Delivered",
  cancelled: "Cancelled",
};
const COLOR = {
  placed: "#6b7280",
  accepted: "#8b5cf6",
  rider_assigned: "#3b82f6",
  picked_up: "#f59e0b",
  delivered: "#16a34a",
  cancelled: "#dc2626",
};
const CENTER = [21.1458, 79.0882];
const MAX_CARDS = 30;

const riderColor = (r) =>
  r.active_orders.length >= 2 ? "#dc2626" : r.active_orders.length === 1 ? "#f59e0b" : "#16a34a";

function timeAgo(iso) {
  const s = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000);
  if (s < 60) return `${Math.floor(s)}s ago`;
  if (s < 3600) return `${Math.floor(s / 60)}m ago`;
  if (s < 86400) return `${Math.floor(s / 3600)}h ago`;
  return `${Math.floor(s / 86400)}d ago`;
}

const targetOf = (o) =>
  o.status === "rider_assigned" ? [o.store.lat, o.store.lng] : [o.customer_lat, o.customer_lng];

function Stat({ label, value, color }) {
  return (
    <div className="stat" style={{ borderLeftColor: color }}>
      <div className="stat-value">{value}</div>
      <div className="stat-label">{label}</div>
    </div>
  );
}

function NewOrder({ stores, onCreated }) {
  const [f, setF] = useState({ store_id: "", customer_name: "", customer_lat: "21.14", customer_lng: "79.08", amount: "250" });
  const [msg, setMsg] = useState({ text: "", ok: true });
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    try {
      await api("/orders", {
        method: "POST",
        body: {
          store_id: Number(f.store_id || stores[0]?.id),
          customer_name: f.customer_name,
          customer_lat: Number(f.customer_lat),
          customer_lng: Number(f.customer_lng),
          amount: Number(f.amount),
        },
      });
      setMsg({ text: "Order created. Accept it within 2 minutes.", ok: true });
      setF({ ...f, customer_name: "" });
      onCreated();
    } catch (err) {
      setMsg({ text: err.message, ok: false });
    }
  };

  return (
    <form className="panel" onSubmit={submit}>
      <h3>New order</h3>
      <label>Store</label>
      <select value={f.store_id} onChange={set("store_id")}>
        {stores.map((s) => (
          <option key={s.id} value={s.id}>{s.name}</option>
        ))}
      </select>
      <label>Customer</label>
      <input placeholder="Customer name" value={f.customer_name} onChange={set("customer_name")} required />
      <label>Customer location (lat, lng)</label>
      <div className="row">
        <input placeholder="Lat" value={f.customer_lat} onChange={set("customer_lat")} required />
        <input placeholder="Lng" value={f.customer_lng} onChange={set("customer_lng")} required />
      </div>
      <label>Amount (₹)</label>
      <input placeholder="Amount" value={f.amount} onChange={set("amount")} required />
      <button className="primary block">Create order</button>
      {msg.text && <div className={msg.ok ? "hint ok" : "hint bad"}>{msg.text}</div>}
    </form>
  );
}

export default function Admin() {
  const [orders, setOrders] = useState([]);
  const [riders, setRiders] = useState([]);
  const [stores, setStores] = useState([]);
  const [selected, setSelected] = useState(null);
  const [error, setError] = useState("");
  const [updated, setUpdated] = useState(null);

  const loadOrders = useCallback(
    () => api("/orders?limit=500").then((d) => { setOrders(d); setError(""); }).catch((e) => setError(e.message)),
    []
  );
  const loadRiders = useCallback(
    () =>
      api("/riders")
        .then((d) => { setRiders(d); setUpdated(new Date()); setError(""); })
        .catch((e) => setError(e.message)),
    []
  );

  useEffect(() => {
    api("/stores").then(setStores).catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    loadOrders();
    loadRiders();
    const a = setInterval(loadOrders, 3000);
    const b = setInterval(loadRiders, 1500);
    return () => {
      clearInterval(a);
      clearInterval(b);
    };
  }, [loadOrders, loadRiders]);

  const act = async (id, action) => {
    try {
      await api(`/orders/${id}/${action}`, { method: "POST" });
      setError("");
      loadOrders();
      loadRiders();
    } catch (e) {
      setError(e.message);
    }
  };

  const by = Object.fromEntries(COLUMNS.map((s) => [s, orders.filter((o) => o.status === s)]));
  const riderName = (id) => riders.find((r) => r.id === id)?.name ?? `#${id}`;
  const sel = riders.find((r) => r.id === selected);

  const active = by.rider_assigned.length + by.picked_up.length;
  const freeRiders = riders.filter((r) => r.active_orders.length === 0).length;
  const closed = by.delivered.length + by.cancelled.length;
  const cancelRate = closed ? Math.round((by.cancelled.length / closed) * 100) : 0;

  return (
    <>
      <Header title="Delivery Console" />
      {error && <div className="error banner">{error}</div>}

      <main className="admin">
        <div className="statbar">
          <Stat label="Total orders" value={orders.length} color="#111827" />
          <Stat label="Active deliveries" value={active} color={COLOR.picked_up} />
          <Stat label="Free riders" value={`${freeRiders} / ${riders.length}`} color={COLOR.delivered} />
          <Stat label="Delivered" value={by.delivered.length} color={COLOR.delivered} />
          <Stat label="Cancel rate" value={`${cancelRate}%`} color={COLOR.cancelled} />
          <div className="live">
            <span className="pulse" /> Live
            <div className="muted">{updated ? updated.toLocaleTimeString() : "connecting…"}</div>
          </div>
        </div>

        <div className="top">
          <div className="map-wrap">
            <MapContainer center={CENTER} zoom={12} className="map">
              <TileLayer
                attribution="&copy; OpenStreetMap contributors"
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />
              {stores.map((s) => (
                <CircleMarker key={`s${s.id}`} center={[s.lat, s.lng]} radius={6}
                  pathOptions={{ color: "#1d4ed8", fillColor: "#3b82f6", fillOpacity: 0.9, weight: 2 }}>
                  <Tooltip>{s.name}</Tooltip>
                </CircleMarker>
              ))}

              {riders.map((r) => {
                const o = r.active_orders[0];
                if (!o) return null;
                return (
                  <Polyline key={`l${r.id}`} positions={[[r.lat, r.lng], targetOf(o)]}
                    pathOptions={{
                      color: COLOR[o.status],
                      weight: r.id === selected ? 4 : 2,
                      opacity: r.id === selected ? 0.95 : 0.55,
                      dashArray: "6 6",
                    }} />
                );
              })}

              {sel?.active_orders.map((o) => (
                <CircleMarker key={`d${o.id}`} center={[o.customer_lat, o.customer_lng]} radius={6}
                  pathOptions={{ color: "#111827", fillColor: "#fff", fillOpacity: 1, weight: 2 }}>
                  <Tooltip>Drop: {o.customer_name} (#{o.id})</Tooltip>
                </CircleMarker>
              ))}

              {riders.map((r) => (
                <CircleMarker key={r.id} center={[r.lat, r.lng]} radius={r.id === selected ? 12 : 9}
                  pathOptions={{ color: "#111", weight: r.id === selected ? 3 : 1.5, fillColor: riderColor(r), fillOpacity: 0.95 }}
                  eventHandlers={{ click: () => setSelected(r.id) }}>
                  <Tooltip>{r.name} · {r.active_orders.length} order(s)</Tooltip>
                </CircleMarker>
              ))}
            </MapContainer>
            <div className="legend">
              <span><i className="dot" style={{ background: "#16a34a" }} /> Free rider</span>
              <span><i className="dot" style={{ background: "#f59e0b" }} /> 1 order</span>
              <span><i className="dot" style={{ background: "#dc2626" }} /> 2 orders (full)</span>
              <span><i className="dot" style={{ background: "#3b82f6" }} /> Store</span>
              <span><i className="dot ring" /> Drop point</span>
            </div>
          </div>

          <aside className="side">
            <NewOrder stores={stores} onCreated={loadOrders} />
            <div className="panel">
              <h3>Rider details</h3>
              {!sel && <div className="muted">Click a rider on the map.</div>}
              {sel && (
                <>
                  <div className="rider-head">
                    <b>{sel.name}</b>
                    <span className="pill" style={{ background: riderColor(sel) }}>
                      {sel.active_orders.length} / 2 orders
                    </span>
                  </div>
                  <div className="muted">{sel.lat.toFixed(5)}, {sel.lng.toFixed(5)}</div>
                  {sel.active_orders.length === 0 && <div className="muted">No active orders.</div>}
                  {sel.active_orders.map((o) => (
                    <div key={o.id} className="card" style={{ borderLeftColor: COLOR[o.status] }}>
                      <b>#{o.id}</b> <span className={`tag tag-${o.status}`}>{LABEL[o.status]}</span>
                      <div className="muted">{o.store.name} → {o.customer_name}</div>
                    </div>
                  ))}
                </>
              )}
            </div>
          </aside>
        </div>

        <div className="board">
          {COLUMNS.map((s) => (
            <div key={s} className="col" style={{ borderTopColor: COLOR[s] }}>
              <h3>
                {LABEL[s]} <span className="count" style={{ background: COLOR[s] }}>{by[s].length}</span>
              </h3>
              <div className="cards">
                {by[s].length === 0 && <div className="muted empty">No orders</div>}
                {by[s].slice(0, MAX_CARDS).map((o) => (
                  <div key={o.id} className="card" style={{ borderLeftColor: COLOR[s] }}>
                    <div className="card-top">
                      <b>#{o.id}</b>
                      <span className="muted">{timeAgo(o.created_at)}</span>
                    </div>
                    <div>{o.store.name}</div>
                    <div className="muted">{o.customer_name} · ₹{o.amount}</div>
                    {o.rider_id && <div className="muted">Rider: {riderName(o.rider_id)}</div>}
                    {s === "accepted" && !o.rider_id && <div className="muted">Waiting for a free rider…</div>}
                    {(s === "placed" || s === "accepted") && (
                      <div className="actions">
                        {s === "placed" && <button className="primary" onClick={() => act(o.id, "accept")}>Accept</button>}
                        <button className="danger" onClick={() => act(o.id, "cancel")}>Cancel</button>
                      </div>
                    )}
                  </div>
                ))}
                {by[s].length > MAX_CARDS && <div className="muted">+{by[s].length - MAX_CARDS} more</div>}
              </div>
            </div>
          ))}
        </div>
      </main>
    </>
  );
}