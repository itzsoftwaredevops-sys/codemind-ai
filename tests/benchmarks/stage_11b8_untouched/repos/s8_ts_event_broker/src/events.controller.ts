import { Controller, Get, Post } from "@nestjs/common";
import { dispatch as publishEvent } from "./publisher";

@Controller("events")
export class EventsController {
  @Get("status")
  getBrokerStatus(): { healthy: boolean } {
    return { healthy: true };
  }

  @Post("publish")
  publish(): { queued: boolean; topic: string } {
    return publishEvent({ topic: "orders.created", payload: "{}" });
  }
}
