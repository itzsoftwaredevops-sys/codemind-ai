import express from "express";
import { telemetryRouter } from "./routes/telemetry";

export const fleetApp = express();
fleetApp.use("/api/fleet", telemetryRouter);
