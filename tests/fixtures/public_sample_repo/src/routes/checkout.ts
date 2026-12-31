import { calculateOrderTotal, type LineItem } from "../lib/pricing";
import { recordBillingEvent } from "../services/audit";

interface HttpRequest {
  body: { items: LineItem[]; discountPct?: number; taxRate?: number };
}

interface HttpResponse {
  json: (payload: unknown) => void;
}

interface ExpressLikeRouter {
  post: (path: string, handler: (req: HttpRequest, res: HttpResponse) => void) => void;
}

export function registerCheckoutRoutes(router: ExpressLikeRouter): void {
  router.post("/checkout", (req, res) => {
    const items = req.body.items ?? [];
    const total = calculateOrderTotal(
      items,
      req.body.discountPct ?? 0,
      req.body.taxRate ?? 0.075,
      true
    );
    recordBillingEvent("CHECKOUT_CALCULATED", total.totalCents);
    res.json({ status: "quoted", ...total });
  });
}
