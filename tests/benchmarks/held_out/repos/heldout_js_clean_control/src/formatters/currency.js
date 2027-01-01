export function formatCurrency(amount, currencyCode = "USD") {
  const rounded = Math.round(Number(amount) * 100) / 100;
  return `${currencyCode} ${rounded.toFixed(2)}`;
}
