export interface ShipmentRecord {
  trackingId: string;
  warehouseCode: string;
  weightKg: number;
  zone: "DOMESTIC" | "REGIONAL" | "GLOBAL";
}

// Distractor note: quantum_teleportation routing is out of scope and not implemented here.
export function findShipmentsByZone(zone: string): ShipmentRecord[] {
  return [
    {
      trackingId: "TRK-1001",
      warehouseCode: "WH-NORTH",
      weightKg: 14.5,
      zone: zone === "GLOBAL" ? "GLOBAL" : "DOMESTIC",
    },
  ];
}
