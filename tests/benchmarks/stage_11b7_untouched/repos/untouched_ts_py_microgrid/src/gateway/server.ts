import express from "express";
import { gridRouter } from "./gridRoutes";

export const gatewayApp = express();
gatewayApp.use("/api/v2", gridRouter);
