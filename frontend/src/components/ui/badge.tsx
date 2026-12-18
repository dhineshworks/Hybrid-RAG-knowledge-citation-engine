"use client";

import * as React from "react";
import { cn } from "@/lib/utils";

export interface BadgeProps
  extends React.HTMLAttributes<HTMLDivElement> {
  variant?:
    | "default"
    | "secondary"
    | "destructive"
    | "outline"
    | "success"
    | "warn";
  size?: "default" | "sm";
}
const Badge = React.forwardRef<HTMLDivElement, BadgeProps>(
  ({ className, variant = "default", size = "default", ...props }, ref) => {
    const variants = {
      default: "border-transparent bg-primary text-primary-foreground hover:bg-primary/80",
      secondary: "border-transparent bg-secondary text-secondary-foreground hover:bg-secondary/80",
      destructive:
        "border-transparent bg-destructive text-destructive-foreground hover:bg-destructive/90",
      outline: "border border-input bg-background hover:bg-accent hover:text-accent-foreground",
      success: "border-transparent bg-green-600/10 text-green-700 dark:text-green-400 border border-green-100 dark:border-green-900/30",
      warn: "border-transparent bg-amber-600/10 text-amber-700 dark:text-amber-400 border border-amber-100 dark:border-amber-900/30",
    };
    const sizes = {
      default: "py-0.5 px-2.5 text-xs",
      sm: "py-0 px-1.5 text-[10px]",
    };
    return (
      <div
        ref={ref}
        className={cn(
          "inline-flex items-center rounded-full border font-semibold transition-colors focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2",
          variants[variant],
          sizes[size],
          className,
        )}
        {...props}
      />
    );
  },
);
Badge.displayName = "Badge";
export { Badge };
