// Compartilhado pela loja e pelo orçamento de viagem.
const form = document.getElementById("converter");
const button = form.querySelector("button[type=submit]");
const buttonLabel = button.textContent;
const message = document.getElementById("message");
const output = document.getElementById("output");
const itemsTable = document.getElementById("items");
const isStore = form.dataset.context === "store";
let pending;

function setLoading(loading) {
  button.disabled = loading;
  button.textContent = loading ? "Convertendo…" : buttonLabel;
  form.setAttribute("aria-busy", String(loading));
}

function reset() {
  pending?.abort();
  pending = undefined;
  output.hidden = true;
  message.textContent = "";
  message.className = "";
  setLoading(false);
}

function addItem(name, amount, currency, quantity = 1) {
  if (itemsTable.children.length >= 100) {
    message.className = "error";
    message.textContent = "O limite é de 100 itens por conversão.";
    return;
  }

  const row = document.createElement("tr");
  row.innerHTML = `
    <td><input class="item-name" aria-label="Nome do item" maxlength="100" required></td>
    <td><input class="item-amount" aria-label="Valor unitário" type="number"
      min="0.00000001" max="1000000000000" step="any" required></td>
    <td><select class="item-currency" aria-label="Moeda do item">
      <option>USD</option><option>EUR</option><option>BRL</option><option>GBP</option>
    </select></td>
    <td><input class="item-quantity" aria-label="Quantidade" type="number"
      min="1" max="99" step="1" required></td>
    <td><button type="button" class="remove-item">Remover</button></td>
  `;
  row.querySelector(".item-name").value = name;
  row.querySelector(".item-amount").value = amount;
  row.querySelector(".item-currency").value = currency;
  row.querySelector(".item-quantity").value = quantity;

  // Na loja, apenas a quantidade é editável. As despesas de viagem são livres.
  row.querySelector(".item-name").readOnly = isStore;
  row.querySelector(".item-amount").readOnly = isStore;
  row.querySelector(".item-currency").disabled = isStore;
  itemsTable.appendChild(row);
  reset();
}

function getItems() {
  const items = [];
  for (const row of itemsTable.rows) {
    items.push({
      name: row.querySelector(".item-name").value,
      amount: row.querySelector(".item-amount").value,
      currency: row.querySelector(".item-currency").value,
      quantity: Number(row.querySelector(".item-quantity").value),
    });
  }
  return items;
}

function money(value, currency) {
  return new Intl.NumberFormat("pt-BR", {
    style: "currency",
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(Number(value));
}

function showResult(data) {
  const results = document.getElementById("converted-items");
  results.replaceChildren();
  const sources = {
    external_api: "Provedor",
    cache_fallback: "Cache",
    same_currency: "Mesma moeda",
  };
  const dateFormat = new Intl.DateTimeFormat("pt-BR", {
    dateStyle: "short",
    timeStyle: "short",
  });

  for (const item of data.items) {
    const row = document.createElement("tr");
    const date = dateFormat.format(new Date(item.timestamp));
    const cells = [
      `${item.name} × ${item.quantity}`,
      money(item.original_amount, item.currency),
      money(item.converted_amount, data.to_currency),
      `1 ${item.currency} = ${item.exchange_rate} ${data.to_currency} · ${sources[item.source]} · ${date}`,
    ];
    for (const text of cells) {
      const cell = document.createElement("td");
      cell.textContent = text;
      row.appendChild(cell);
    }
    results.appendChild(row);
  }

  document.getElementById("result").textContent = money(data.total_amount, data.to_currency);
  document.getElementById("quote").textContent = data.used_cache
    ? "Parte das cotações veio do cache. Confira as datas de cada item."
    : "Itens convertidos e total calculado pelo serviço.";
  output.hidden = false;
}

function responseError(response, data) {
  if (response.status === 503) {
    return "Falta cotação válida para algum item. O total não foi calculado. Tente novamente.";
  }
  if (response.status === 422) {
    if (typeof data.detail === "string") return data.detail;
    return "Confira os nomes, as moedas, as quantidades e os valores positivos (até 8 casas decimais).";
  }
  return "Não foi possível converter. Tente novamente.";
}

async function convert(event) {
  event.preventDefault();
  if (!form.reportValidity()) return;
  reset();
  const items = getItems();
  if (items.length === 0) {
    message.className = "error";
    message.textContent = "Adicione pelo menos um item antes de converter.";
    return;
  }

  const active = new AbortController();
  pending = active;
  const timeout = setTimeout(() => active.abort("timeout"), 60000);
  setLoading(true);
  try {
    const response = await fetch("/api/v1/convert/batch", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({
        to_currency: document.getElementById("to").value,
        items,
      }),
      signal: active.signal,
    });
    const data = await response.json();
    if (!response.ok) throw new Error(responseError(response, data));
    if (pending !== active) return;
    showResult(data);
  } catch (error) {
    if (pending !== active) return;
    message.className = "error";
    if (active.signal.reason === "timeout") {
      message.textContent = "A consulta demorou demais. Tente novamente.";
    } else if (error instanceof TypeError) {
      message.textContent = "Não foi possível conectar ao serviço.";
    } else {
      message.textContent = error.message;
    }
  } finally {
    clearTimeout(timeout);
    if (pending === active) {
      pending = undefined;
      setLoading(false);
    }
  }
}

itemsTable.addEventListener("click", (event) => {
  if (event.target.classList.contains("remove-item")) {
    event.target.closest("tr").remove();
    reset();
  }
});
form.addEventListener("input", reset);
form.addEventListener("submit", convert);
