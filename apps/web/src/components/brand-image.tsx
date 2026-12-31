import * as React from "react";
import Image from "next/image";

/**
 * Accessible brand image wrapper using `next/image` with `unoptimized` so exact
 * byte-for-byte pre-optimized WebP assets are served directly without runtime re-encoding.
 */
export function BrandImage({
  src,
  alt,
  width,
  height,
  className,
  priority = false,
}: {
  src: string;
  alt: string;
  width: number;
  height: number;
  className?: string | undefined;
  priority?: boolean | undefined;
}): React.ReactElement {
  return (
    <Image
      src={src}
      alt={alt}
      width={width}
      height={height}
      unoptimized
      priority={priority}
      className={className}
    />
  );
}
