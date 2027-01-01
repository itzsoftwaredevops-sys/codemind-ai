import { findShipmentsByZone, ShipmentRecord } from "../repositories/shipmentRepo";
import { computeTariffTier } from "../utils/tariffCalc";

export interface DispatchQuote {
  shipment: ShipmentRecord;
  tariffUsd: number;
}

export function buildDispatchQuotes(zone: string, distanceKm: number): DispatchQuote[] {
  const rows = findShipmentsByZone(zone);
  return rows.map((shipment) => ({
    shipment,
    tariffUsd: computeTariffTier(shipment.weightKg, distanceKm, false, false, true),
  }));
}
