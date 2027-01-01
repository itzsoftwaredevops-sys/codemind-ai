import express from "express";
import { lockerRouter } from "./routes/lockers";

export const parcelApp = express();
parcelApp.use("/api/lockers", lockerRouter);
