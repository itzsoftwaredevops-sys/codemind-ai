import { buildOrderSummary } from "../services/orderService";

interface RouterLike {
  get: (path: string, handler: (req: unknown, res: { json: (v: unknown) => void }) => void) => void;
  post: (path: string, handler: (req: unknown, res: { json: (v: unknown) => void }) => void) => void;
}

export function registerOrderRoutes(router: RouterLike): void {
  router.get("/orders", (_req, res) => {
    res.json(buildOrderSummary(1, 49.99));
  });

  router.post("/orders", (_req, res) => {
    res.json(buildOrderSummary(2, 99.5));
  });
}
