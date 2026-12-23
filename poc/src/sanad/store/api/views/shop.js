const $ = (id) => document.getElementById(id);
const el = (tag, props = {}, ...children) => { const node = Object.assign(document.createElement(tag), props); node.append(...children); return node; };
let shown = "", place = [], settings;

async function refresh() {
  const home = await (await fetch(`/api/home?customer=${$("customer").value}`)).json();
  if ($("items").matches(":hover")) home.items.sort((a, b) => place.indexOf(a.item.sku) - place.indexOf(b.item.sku)); // never move things under the pointer
  place = home.items.map((i) => i.item.sku);
  const now = JSON.stringify(home);
  if (now === shown) return;
  shown = now;
  $("hello").textContent = `Welcome, ${home.greeting}`;
  $("why").textContent = `${home.advice.reason}.${home.advice.segment ? ` Segment: ${home.advice.segment}.` : ""}`;
  $("offers").replaceChildren(...home.offers.map((o) => el("div", { className: "offer" }, el("b", { textContent: o.discount ? `${o.discount}%` : "✦" }), el("p", { textContent: o.message_en }), el("p", { dir: "rtl", lang: "ar", textContent: o.message_ar }))));
  $("items").replaceChildren(...home.items.map(({ item, price, discount }) => {
    const line = el("div", { className: "price" }); if (discount) line.append(el("s", { textContent: `SAR ${item.price}` })); line.append(`SAR ${discount ? price.toFixed(2) : price}`);
    const card = el("article", { className: "card" }, el("div", { className: "picture", textContent: item.picture }), el("h3", { textContent: item.name }), line);
    if (discount) card.append(el("span", { className: "off", textContent: `-${discount}%` }));
    card.append(el("div", { className: "row" }, el("button", { textContent: "Look", onclick: () => record("view", item) }), el("button", { textContent: "Buy", onclick: () => record("purchase", item) })));
    return card;
  }));
}

async function record(kind, item) {
  const answer = await fetch("/api/events", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ customer: $("customer").value, kind, sku: item.sku }) });
  const note = $("note"); note.textContent = answer.ok ? `${kind === "view" ? "Looked at" : "Bought"} ${item.name}` : "That could not be recorded"; note.hidden = false;
  clearTimeout(record.timer); record.timer = setTimeout(() => { note.hidden = true; }, 2500);
  refresh();
}

function openChat() { $("chat").src = `${settings.assistant_page}/?compact=1&customer=${$("customer").value}`; }
$("ask").onclick = () => { $("chat").hidden = !$("chat").hidden; $("ask").setAttribute("aria-expanded", !$("chat").hidden); $("ask").textContent = $("chat").hidden ? "Ask Sanad" : "Close"; if (!$("chat").hidden) openChat(); };
$("customer").onchange = () => { refresh(); if (!$("chat").hidden) openChat(); };
(async () => { settings = await (await fetch("/api/settings")).json(); await refresh(); setInterval(() => refresh().catch(() => {}), 2000); })();
