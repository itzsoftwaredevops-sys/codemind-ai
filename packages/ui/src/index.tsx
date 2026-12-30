import * as React from "react";
import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";
import { AlertCircle, AlertTriangle, CheckCircle2, Info, X } from "lucide-react";

export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs));
}

export type ButtonVariant = "primary" | "secondary" | "ghost" | "danger" | "outline";
export type ButtonSize = "sm" | "md" | "lg";

export function buttonClasses({
  variant = "primary",
  size = "md",
  className,
}: {
  variant?: ButtonVariant | undefined;
  size?: ButtonSize | undefined;
  className?: string | undefined;
} = {}): string {
  const variants: Record<ButtonVariant, string> = {
    primary:
      "bg-[#EFC575] text-[#201A0D] hover:bg-[#F7D794] active:bg-[#E2B45E] border border-[#EFC575] font-semibold",
    secondary:
      "bg-[#1B1D21] text-[#F5F4EF] hover:bg-[#24262C] active:bg-[#141518] border border-[#2C2D30] hover:border-[#686B73]",
    outline:
      "bg-transparent text-[#F5F4EF] hover:bg-[#1B1D21] border border-[#2C2D30] hover:border-[#686B73]",
    ghost:
      "bg-transparent text-[#B0B3BC] hover:bg-[#1B1D21] hover:text-[#F5F4EF] border border-transparent",
    danger:
      "bg-[#2C1719] text-[#FF8989] hover:bg-[#3A1E21] border border-[#6C3238] hover:border-[#FF8989]/70",
  };

  const sizes: Record<ButtonSize, string> = {
    sm: "h-8 px-3 text-xs rounded-[6px]",
    md: "h-9 px-4 text-sm rounded-[7px]",
    lg: "h-11 px-5 text-sm rounded-[8px]",
  };

  return cn(
    "inline-flex items-center justify-center gap-2 font-medium whitespace-nowrap transition-colors duration-150",
    "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#EFC575] focus-visible:ring-offset-2 focus-visible:ring-offset-[#0C0D0F]",
    "disabled:pointer-events-none disabled:opacity-45 disabled:cursor-not-allowed",
    variants[variant],
    sizes[size],
    className
  );
}

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant | undefined;
  size?: ButtonSize | undefined;
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = "primary", size = "md", type = "button", ...props }, ref) => (
    <button
      ref={ref}
      type={type}
      className={buttonClasses({ variant, size, className })}
      {...props}
    />
  )
);
Button.displayName = "Button";

export interface LinkButtonProps extends React.AnchorHTMLAttributes<HTMLAnchorElement> {
  variant?: ButtonVariant | undefined;
  size?: ButtonSize | undefined;
}

export const LinkButton = React.forwardRef<HTMLAnchorElement, LinkButtonProps>(
  ({ className, variant = "primary", size = "md", ...props }, ref) => (
    <a
      ref={ref}
      className={buttonClasses({ variant, size, className })}
      {...props}
    />
  )
);
LinkButton.displayName = "LinkButton";

export function Card({
  className,
  ...props
}: React.HTMLAttributes<HTMLDivElement>): React.ReactElement {
  return (
    <div
      className={cn(
        "rounded-[10px] border border-[#2C2D30] bg-[#141518] text-[#F5F4EF]",
        className
      )}
      {...props}
    />
  );
}

export function CardHeader({
  className,
  ...props
}: React.HTMLAttributes<HTMLDivElement>): React.ReactElement {
  return <div className={cn("flex flex-col space-y-1 p-5", className)} {...props} />;
}

export function CardTitle({
  className,
  ...props
}: React.HTMLAttributes<HTMLHeadingElement>): React.ReactElement {
  return (
    <h3
      className={cn("text-base font-semibold tracking-tight text-[#F5F4EF]", className)}
      {...props}
    />
  );
}

export function CardDescription({
  className,
  ...props
}: React.HTMLAttributes<HTMLParagraphElement>): React.ReactElement {
  return <p className={cn("text-sm text-[#B0B3BC] leading-relaxed", className)} {...props} />;
}

export function CardContent({
  className,
  ...props
}: React.HTMLAttributes<HTMLDivElement>): React.ReactElement {
  return <div className={cn("p-5 pt-0", className)} {...props} />;
}

export const Input = React.forwardRef<
  HTMLInputElement,
  React.InputHTMLAttributes<HTMLInputElement>
>(({ className, ...props }, ref) => (
  <input
    ref={ref}
    className={cn(
      "flex h-9 w-full rounded-[7px] border border-[#2C2D30] bg-[#0C0D0F] px-3 py-1.5 text-sm text-[#F5F4EF]",
      "placeholder:text-[#686B73] transition-colors duration-150",
      "hover:border-[#686B73] focus-visible:border-[#EFC575] focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-[#EFC575]",
      "disabled:cursor-not-allowed disabled:opacity-50",
      className
    )}
    {...props}
  />
));
Input.displayName = "Input";

export const Select = React.forwardRef<
  HTMLSelectElement,
  React.SelectHTMLAttributes<HTMLSelectElement>
>(({ className, children, ...props }, ref) => (
  <select
    ref={ref}
    className={cn(
      "flex h-9 rounded-[7px] border border-[#2C2D30] bg-[#0C0D0F] px-3 py-1.5 text-sm text-[#F5F4EF]",
      "transition-colors duration-150 hover:border-[#686B73]",
      "focus-visible:border-[#EFC575] focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-[#EFC575]",
      "disabled:cursor-not-allowed disabled:opacity-50",
      className
    )}
    {...props}
  >
    {children}
  </select>
));
Select.displayName = "Select";

export const Textarea = React.forwardRef<
  HTMLTextAreaElement,
  React.TextareaHTMLAttributes<HTMLTextAreaElement>
>(({ className, ...props }, ref) => (
  <textarea
    ref={ref}
    className={cn(
      "flex min-h-[84px] w-full rounded-[7px] border border-[#2C2D30] bg-[#0C0D0F] px-3 py-2 text-sm text-[#F5F4EF]",
      "placeholder:text-[#686B73] transition-colors duration-150",
      "hover:border-[#686B73] focus-visible:border-[#EFC575] focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-[#EFC575]",
      "disabled:cursor-not-allowed disabled:opacity-50",
      className
    )}
    {...props}
  />
));
Textarea.displayName = "Textarea";

export type BadgeTone =
  | "neutral"
  | "gold"
  | "success"
  | "warning"
  | "error"
  | "info"
  | "blue"
  | "violet"
  | "green"
  | "amber"
  | "red";

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  tone?: BadgeTone | undefined;
}

export function Badge({
  className,
  tone = "neutral",
  ...props
}: BadgeProps): React.ReactElement {
  const tones: Record<BadgeTone, string> = {
    neutral: "border-[#2C2D30] bg-[#1B1D21] text-[#B0B3BC]",
    gold: "border-[#EFC575]/45 bg-[#28231A] text-[#EFC575]",
    success: "border-[#89D8B4]/35 bg-[#89D8B4]/10 text-[#89D8B4]",
    warning: "border-[#FFAE6B]/40 bg-[#FFAE6B]/10 text-[#FFAE6B]",
    error: "border-[#FF8989]/40 bg-[#FF8989]/10 text-[#FF8989]",
    info: "border-[#A9CAEF]/35 bg-[#A9CAEF]/10 text-[#A9CAEF]",
    // Semantic aliases preserved for compatibility during incremental refinement
    blue: "border-[#A9CAEF]/35 bg-[#A9CAEF]/10 text-[#A9CAEF]",
    violet: "border-[#EFC575]/40 bg-[#28231A] text-[#F7D794]",
    green: "border-[#89D8B4]/35 bg-[#89D8B4]/10 text-[#89D8B4]",
    amber: "border-[#FFAE6B]/40 bg-[#FFAE6B]/10 text-[#FFAE6B]",
    red: "border-[#FF8989]/40 bg-[#FF8989]/10 text-[#FF8989]",
  };
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-[5px] border px-2 py-0.5 text-[11px] font-medium leading-4 tabular-nums",
        tones[tone],
        className
      )}
      {...props}
    />
  );
}

export function StatusNotice({
  tone = "info",
  title,
  message,
  action,
}: {
  tone?: "info" | "success" | "warning" | "error" | undefined;
  title?: string | undefined;
  message: string;
  action?: React.ReactNode | undefined;
}): React.ReactElement {
  const styles = {
    info: "border-[#A9CAEF]/30 bg-[#12161D] text-[#A9CAEF]",
    success: "border-[#89D8B4]/30 bg-[#111917] text-[#89D8B4]",
    warning: "border-[#FFAE6B]/35 bg-[#1B1611] text-[#FFAE6B]",
    error: "border-[#FF8989]/35 bg-[#1E1315] text-[#FF8989]",
  };
  const Icon =
    tone === "success"
      ? CheckCircle2
      : tone === "warning"
        ? AlertTriangle
        : tone === "error"
          ? AlertCircle
          : Info;

  return (
    <div
      role={tone === "error" ? "alert" : "status"}
      className={cn(
        "flex flex-wrap items-start justify-between gap-3 rounded-[8px] border px-3.5 py-3 text-sm",
        styles[tone]
      )}
    >
      <div className="flex min-w-0 items-start gap-2.5">
        <Icon className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
        <div className="space-y-0.5">
          {title ? <p className="text-xs font-semibold text-[#F5F4EF]">{title}</p> : null}
          <p className="text-xs leading-relaxed text-[#D7D8DC]">{message}</p>
        </div>
      </div>
      {action ? <div className="shrink-0">{action}</div> : null}
    </div>
  );
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode | undefined;
}): React.ReactElement {
  return (
    <div className="flex flex-col items-center justify-center rounded-[10px] border border-dashed border-[#2C2D30] bg-[#141518]/60 px-6 py-12 text-center">
      <div className="mb-3 rounded-[8px] border border-[#2C2D30] bg-[#1B1D21] p-3 text-[#EFC575]">
        {icon}
      </div>
      <h4 className="text-sm font-semibold text-[#F5F4EF]">{title}</h4>
      <p className="mt-1.5 max-w-md text-xs leading-relaxed text-[#B0B3BC]">{description}</p>
      {action ? <div className="mt-4">{action}</div> : null}
    </div>
  );
}

export function Skeleton({
  className,
}: {
  className?: string | undefined;
}): React.ReactElement {
  return (
    <div
      aria-hidden="true"
      className={cn("animate-pulse rounded-[6px] bg-[#1B1D21]", className)}
    />
  );
}

export function Table({
  className,
  children,
}: {
  className?: string | undefined;
  children: React.ReactNode;
}): React.ReactElement {
  return (
    <div className="w-full overflow-x-auto rounded-[8px] border border-[#2C2D30]">
      <table className={cn("w-full border-collapse text-left text-xs", className)}>
        {children}
      </table>
    </div>
  );
}

export function TableHead({
  children,
}: {
  children: React.ReactNode;
}): React.ReactElement {
  return (
    <thead className="border-b border-[#2C2D30] bg-[#1B1D21]/80 text-[11px] font-semibold uppercase tracking-wider text-[#B0B3BC]">
      {children}
    </thead>
  );
}

export function TableBody({
  children,
}: {
  children: React.ReactNode;
}): React.ReactElement {
  return <tbody className="divide-y divide-[#2C2D30] bg-[#141518]">{children}</tbody>;
}

export function TableRow({
  className,
  children,
  onClick,
}: {
  className?: string | undefined;
  children: React.ReactNode;
  onClick?: (() => void) | undefined;
}): React.ReactElement {
  return (
    <tr
      onClick={onClick}
      className={cn(
        "transition-colors duration-150 hover:bg-[#1B1D21]/60",
        onClick ? "cursor-pointer" : undefined,
        className
      )}
    >
      {children}
    </tr>
  );
}

export function TableHeaderCell({
  className,
  children,
}: {
  className?: string | undefined;
  children: React.ReactNode;
}): React.ReactElement {
  return <th className={cn("px-3.5 py-2.5 font-semibold whitespace-nowrap", className)}>{children}</th>;
}

export function TableCell({
  className,
  children,
}: {
  className?: string | undefined;
  children: React.ReactNode;
}): React.ReactElement {
  return <td className={cn("px-3.5 py-2.5 text-[#F5F4EF] align-middle", className)}>{children}</td>;
}

export function Dialog({
  open,
  onClose,
  title,
  description,
  children,
  className,
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  description?: string | undefined;
  children: React.ReactNode;
  className?: string | undefined;
}): React.ReactElement | null {
  React.useEffect(() => {
    if (!open) return;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const onKey = (e: KeyboardEvent): void => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => {
      document.body.style.overflow = prevOverflow;
      window.removeEventListener("keydown", onKey);
    };
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
      aria-label={title}
    >
      <div
        className="fixed inset-0 bg-[#070708]/80 backdrop-blur-[2px]"
        onClick={onClose}
        aria-hidden="true"
      />
      <div
        className={cn(
          "relative z-10 w-full max-w-lg rounded-[12px] border border-[#2C2D30] bg-[#141518] shadow-2xl",
          className
        )}
      >
        <div className="flex items-start justify-between gap-4 border-b border-[#2C2D30] px-5 py-4">
          <div className="space-y-1">
            <h2 className="text-base font-semibold text-[#F5F4EF]">{title}</h2>
            {description ? (
              <p className="text-xs text-[#B0B3BC]">{description}</p>
            ) : null}
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close dialog"
            className="rounded-[6px] p-1 text-[#B0B3BC] hover:bg-[#1B1D21] hover:text-[#F5F4EF]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        <div className="p-5">{children}</div>
      </div>
    </div>
  );
}
