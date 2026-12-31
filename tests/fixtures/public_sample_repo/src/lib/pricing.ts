export interface LineItem {
  sku: string;
  unitCents: number;
  quantity: number;
  taxable: boolean;
}

export interface OrderTotalBreakdown {
  subtotalCents: number;
  discountCents: number;
  taxCents: number;
  totalCents: number;
}

export function calculateOrderTotal(
  items: LineItem[],
  discountPct: number,
  taxRate: number,
  applyRounding = true
): OrderTotalBreakdown {
  let subtotalCents = 0;
  let taxableSubtotal = 0;

  for (const item of items) {
    if (item.quantity <= 0 || item.unitCents < 0) {
      continue;
    }
    const lineAmount = item.unitCents * item.quantity;
    subtotalCents += lineAmount;
    if (item.taxable) {
      taxableSubtotal += lineAmount;
    }
  }

  const safeDiscountPct =
    discountPct > 50 ? 50 : discountPct < 0 ? 0 : discountPct;
  const discountCents = Math.round(subtotalCents * (safeDiscountPct / 100));
  const netTaxable = Math.max(0, taxableSubtotal - discountCents);
  const rawTax = netTaxable * Math.max(0, taxRate);
  const taxCents = applyRounding ? Math.round(rawTax) : Math.floor(rawTax);
  const totalCents = subtotalCents - discountCents + taxCents;

  return { subtotalCents, discountCents, taxCents, totalCents };
}
