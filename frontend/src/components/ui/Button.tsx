import { motion, type HTMLMotionProps } from "framer-motion";
import type { ReactNode } from "react";

type Variant = "primary" | "secondary" | "ghost" | "icon";
type Size = "sm" | "md" | "lg";

interface ButtonProps extends Omit<HTMLMotionProps<"button">, "children" | "ref"> {
  variant?: Variant;
  size?: Size;
  isLoading?: boolean;
  leftIcon?: ReactNode;
  rightIcon?: ReactNode;
  children?: ReactNode;
}

const variantClass: Record<Variant, string> = {
  primary:
    "bg-gradient-to-br from-[var(--accent-tertiary)] to-[var(--accent-primary)] " +
    "text-[var(--text-inverse)] font-semibold border border-transparent " +
    "shadow-[var(--shadow-md)] hover:shadow-[var(--shadow-glow-strong)]",
  secondary:
    "bg-[var(--bg-tertiary)] text-[var(--text-primary)] font-medium " +
    "border border-[var(--border-default)] hover:bg-[var(--bg-elevated)] " +
    "hover:border-[var(--border-strong)]",
  ghost:
    "bg-transparent text-[var(--text-secondary)] border border-transparent " +
    "hover:bg-[var(--bg-tertiary)] hover:text-[var(--text-primary)]",
  icon:
    "bg-transparent text-[var(--text-secondary)] border border-transparent " +
    "hover:bg-[var(--bg-tertiary)] hover:text-[var(--text-primary)] p-2",
};

const sizeClass: Record<Size, string> = {
  sm: "px-3 py-1.5 text-sm rounded-xl gap-1.5",
  md: "px-5 py-2.5 text-base rounded-2xl gap-2",
  lg: "px-6 py-3 text-lg rounded-2xl gap-2.5",
};

export function Button({
  variant = "primary",
  size = "md",
  isLoading = false,
  leftIcon,
  rightIcon,
  children,
  className = "",
  disabled,
  ...rest
}: ButtonProps) {
  const base =
    "inline-flex items-center justify-center transition-all " +
    "duration-[var(--duration-normal)] focus-ring disabled:opacity-50 " +
    "disabled:cursor-not-allowed";
  const sizing = variant === "icon" ? "rounded-xl" : sizeClass[size];
  return (
    <motion.button
      whileHover={!disabled && !isLoading ? { y: -1, scale: 1.01 } : undefined}
      whileTap={!disabled && !isLoading ? { y: 0, scale: 0.99 } : undefined}
      disabled={disabled || isLoading}
      className={`${base} ${variantClass[variant]} ${sizing} ${className}`}
      {...rest}
    >
      {isLoading && (
        <motion.span
          className="w-4 h-4 border-2 border-current border-t-transparent rounded-full"
          animate={{ rotate: 360 }}
          transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
        />
      )}
      {!isLoading && leftIcon}
      {children}
      {!isLoading && rightIcon}
    </motion.button>
  );
}
