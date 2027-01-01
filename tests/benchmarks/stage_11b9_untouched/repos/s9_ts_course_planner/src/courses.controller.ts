import { Controller, Get, Post } from "@nestjs/common";
import { checkCreditCap } from "./rules";

@Controller("courses")
export class CoursesController {
  @Get("catalog")
  getCatalog(): { terms: string[] } {
    return { terms: ["2027-A", "2027-B"] };
  }

  @Post("validate")
  validateLoad(): { allowed: boolean } {
    return { allowed: checkCreditCap(18, 24) };
  }
}
