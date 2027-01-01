import { slugifyHeading, truncateExcerpt } from "./strings";

export function buildCardPreview(title, body) {
  return {
    slug: slugifyHeading(title),
    preview: truncateExcerpt(body, 80),
  };
}
