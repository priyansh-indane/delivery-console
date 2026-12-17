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
const CENTER = [21.1458, 79.0882];
const MAX_CARDS = 30;

function riderColor(r) {
  return r.active_orders.length >= 2 ? "#dc2626" : r.active_orders.length === 1 ? "#f59e0b" : "#16a34a";
}

function NewOrder({ stores, onCreated }) {
  const [f, setF] = useState({ store_id: "", customer_name: "", customer_lat: "21.14", customer_lng: "79.08", amount: "250" });
  const [msg, setMsg] = useState("");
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
      setMsg("Order created");
      setF({ ...f, customer_name: "" });
      onCreated();
    } catch (err) {
      setMsg(err.message);
    }
  };

  return (
    <form className="panel new-order" onSubmit={submit}>
      <h3>New order</h3>
      <select value={f.store_id} onChange={set("store_id")}>
        {stores.map((s) => (
          <option key={s.id} value={s.id}>{s.name}</option>
        ))}
      </select>
      <input placeholder="Customer name" value={f.customer_name} onChange={set("customer_name")} required />
      <div className="row">
        <input placeholder="Lat" value={f.customer_lat} onChange={set("customer_lat")} required />
        <input placeholder="Lng" value={f.customer_lng} onChange={set("customer_lng")} required />
      </div>
      <input placeholder="Amount" value={f.amount} onChange={set("amount")} required />
      <button>Create order</button>
      {msg && <div className="muted">{msg}</div>}
    </form>
  );
}

export default function Admin() {
  const [orders, setOrders] = useState([]);
  const [riders, setRiders] = useState([]);
  const [stores, setStores] = useState([]);
  const [selected, setSelected] = useState(null);
  const [error, setError] = useState("");

  const loadOrders = useCallback(
    () => api("/orders?limit=500").then((d) => { setOrders(d); setError(""); }).catch((e) => setError(e.message)),
    []
  );
  const loadRiders = useCallback(
    () => api("/riders").then((d) => { setRiders(d); setError(""); }).catch((e) => setError(e.message)),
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
  const target = (o) =>
    o.status === "rider_assigned" ? [o.store.lat, o.store.lng] : [o.customer_lat, o.customer_lng];

  return (
    <>
      <Header title="Delivery Console" />
      {error && <div className="error banner">{error}</div>}

      <main className="admin">
        <div className="top">
          <div className="map-wrap">
            <MapContainer center={CENTER} zoom={12} className="map">
              <TileLayer
                attribution='&copy; OpenStreetMap contributors'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />
              {stores.map((s) => (
                <CircleMarker key={`s${s.id}`} center={[s.lat, s.lng]} radius={5}
                  pathOptions={{ color: "#2563eb", fillColor: "#2563eb", fillOpacity: 0.9 }}>
                  <Tooltip>{s.name}</Tooltip>
                </CircleMarker>
              ))}
              {sel?.active_orders.slice(0, 1).map((o) => (
                <Polyline key={`l${o.id}`} positions={[[sel.lat, sel.lng], target(o)]}
                  pathOptions={{ color: "#6b7280", dashArray: "6" }} />
              ))}
              {riders.map((r) => (
                <CircleMarker key={r.id} center={[r.lat, r.lng]} radius={r.id === selected ? 12 : 9}
                  pathOptions={{ color: "#111", weight: r.id === selected ? 3 : 1, fillColor: riderColor(r), fillOpacity: 0.95 }}
                  eventHandlers={{ click: () => setSelected(r.id) }}>
                  <Tooltip>{r.name} · {r.active_orders.length} order(s)</Tooltip>
                </CircleMarker>
              ))}
            </MapContainer>
            <div className="legend muted">
              Riders: <span className="dot" style={{ background: "#16a34a" }} /> free
              <span className="dot" style={{ background: "#f59e0b" }} /> 1 order
              <span className="dot" style={{ background: "#dc2626" }} /> 2 orders
              <span className="dot" style={{ background: "#2563eb" }} /> store
            </div>
          </div>

          <aside className="side">
            <NewOrder stores={stores} onCreated={loadOrders} />
            <div className="panel">
              <h3>Rider details</h3>
              {!sel && <div className="muted">Click a rider on the map.</div>}
              {sel && (
                <>
                  <b>{sel.name}</b>
                  <div className="muted">{sel.lat.toFixed(5)}, {sel.lng.toFixed(5)}</div>
                  {sel.active_orders.length === 0 && <div className="muted">No active orders.</div>}
                  {sel.active_orders.map((o) => (
                    <div key={o.id} className="card">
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
            <div key={s} className="col">
              <h3>
                {LABEL[s]} <span className="count">{by[s].length}</span>
              </h3>
              <div className="cards">
                {by[s].slice(0, MAX_CARDS).map((o) => (
                  <div key={o.id} className="card">
                    <b>#{o.id}</b> {o.store.name}
                    <div className="muted">{o.customer_name} · ₹{o.amount}</div>
                    {o.rider_id && <div className="muted">Rider: {riderName(o.rider_id)}</div>}
                    {s === "accepted" && !o.rider_id && <div className="muted">Waiting for a free rider…</div>}
                    <div className="actions">
                      {s === "placed" && <button onClick={() => act(o.id, "accept")}>Accept</button>}
                      {(s === "placed" || s === "accepted") && (
                        <button className="danger" onClick={() => act(o.id, "cancel")}>Cancel</button>
                      )}
                    </div>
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