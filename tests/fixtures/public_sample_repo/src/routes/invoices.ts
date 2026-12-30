import { calculateOrderTotal, type LineItem } from "../lib/pricing";

interface HttpRequest {
  params: { id: string };
  query: { discountPct?: string; taxRate?: string };
  body?: { items?: LineItem[] };
}

interface HttpResponse {
  json: (payload: unknown) => void;
}

interface ExpressLikeRouter {
  get: (path: string, handler: (req: HttpRequest, res: HttpResponse) => void) => void;
}

export function registerInvoiceRoutes(router: ExpressLikeRouter): void {
  router.get("/invoices/:id/preview", (req, res) => {
    const items = req.body?.items ?? [];
    const discountPct = Number(req.query.discountPct ?? 0);
    const taxRate = Number(req.query.taxRate ?? 0.075);
    const preview = calculateOrderTotal(items, discountPct, taxRate, true);
    res.json({ invoiceId: req.params.id, ...preview });
  });
}
