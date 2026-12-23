const $ = (id) => document.getElementById(id);
const el = (tag, props = {}, ...children) => { const node = Object.assign(document.createElement(tag), props); node.append(...children); return node; };
let shown = "", settings;

async function refresh() {
  const home = await (await fetch(`/api/home?customer=${$("customer").value}`)).json();
  const now = JSON.stringify(home);
  if (now === shown) return;
  shown = now;
  $("hello").textContent = `Welcome, ${home.greeting}`;
  $("offers").replaceChildren(...home.offers.map((o) => el("div", { className: "offer" }, el("b", { textContent: o.discount ? `${o.discount}%` : "✦" }), el("p", { textContent: o.message_en }), el("p", { dir: "rtl", lang: "ar", textContent: o.message_ar }))));
  $("items").replaceChildren(...home.items.map(({ item, price, discount }) => {
    const line = el("div", { className: "price" }); if (discount) line.append(el("s", { textContent: `SAR ${item.price}` })); line.append(`SAR ${discount ? price.toFixed(2) : price}`);
    const card = el("article", { className: "card" }, el("div", { className: "picture", textContent: item.picture }), el("h3", { textContent: item.name }), line);
    if (discount) card.append(el("span", { className: "off", textContent: `-${discount}%` }));
    return card;
  }));
}

function openChat() { $("chat").src = `${settings.assistant_page}/?compact=1&customer=${$("customer").value === "c2" ? "c2" : "c1"}`; }
$("ask").onclick = () => { $("chat").hidden = !$("chat").hidden; $("ask").setAttribute("aria-expanded", !$("chat").hidden); $("ask").textContent = $("chat").hidden ? "Ask Sanad" : "Close"; if (!$("chat").hidden) openChat(); };
$("customer").onchange = () => { refresh(); if (!$("chat").hidden) openChat(); };
(async () => { settings = await (await fetch("/api/settings")).json(); await refresh(); setInterval(() => refresh().catch(() => {}), 2000); })();
