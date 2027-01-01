import { Router, Request, Response } from "express";
import { classifyConsumptionBand, computeFuelEfficiency } from "../analytics/fuel";

export const telemetryRouter = Router();

export function getEfficiency(req: Request, res: Response): void {
  const km = Number(req.query.km ?? 100);
  const liters = Number(req.query.liters ?? 10);
  const kmPerLiter = computeFuelEfficiency(km, liters);
  res.json({ kmPerLiter, band: classifyConsumptionBand(kmPerLiter) });
}

telemetryRouter.get("/efficiency", getEfficiency);

telemetryRouter.post("/trips", (req: Request, res: Response) => {
  res.status(201).json({ recorded: Boolean(req.body?.plate) });
});
