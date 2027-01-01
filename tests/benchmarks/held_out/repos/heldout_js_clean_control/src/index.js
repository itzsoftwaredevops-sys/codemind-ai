import { formatCurrency } from "./formatters/currency";
import { formatIsoDate } from "./formatters/dates";

export function buildReceiptLine(amount, currencyCode, year, month, day) {
  return `${formatIsoDate(year, month, day)}: ${formatCurrency(amount, currencyCode)}`;
}
