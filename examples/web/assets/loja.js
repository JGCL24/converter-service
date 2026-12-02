const products = {
  fone: {name: "Fone de ouvido", amount: "49.90", currency: "USD"},
  mouse: {name: "Mouse sem fio", amount: "19.90", currency: "EUR"},
  teclado: {name: "Teclado", amount: "39.90", currency: "USD"},
};

for (const addButton of document.querySelectorAll(".add-product")) {
  addButton.addEventListener("click", () => {
    const product = products[addButton.dataset.product];
    addItem(product.name, product.amount, product.currency);
  });
}

// O carrinho começa com produtos em duas moedas diferentes.
addItem("Fone de ouvido", "49.90", "USD");
addItem("Mouse sem fio", "19.90", "EUR");
