import { Router, Request, Response } from "express";
import { calculateStorageFee } from "../fees";

export const lockerRouter = Router();

lockerRouter.get("/fee", (req: Request, res: Response) => {
  const fee = calculateStorageFee(Number(req.query.hours || 0), Number(req.query.kg || 1));
  res.json({ fee });
});
