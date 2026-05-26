import { forwardRef, type InputHTMLAttributes, type ReactNode } from "react";

type Variant = "default" | "hero";

interface InputProps extends Omit<InputHTMLAttributes<HTMLInputElement>, "size"> {
  variant?: Variant;
  leftIcon?: ReactNode;
  rightIcon?: ReactNode;
  error?: string;
  label?: string;
  helperText?: string;
}

const variantClass: Record<Variant, string> = {
  default:
    "px-4 py-3 text-base rounded-2xl " +
    "bg-[var(--bg-tertiary)] " +
    "border border-[var(--border-default)] " +
    "hover:border-[var(--border-strong)] " +
    "focus:border-[var(--accent-primary)] " +
    "focus:shadow-[0_0_0_4px_var(--accent-glow)] " +
    "focus:bg-[var(--bg-elevated)]",
  hero:
    "px-6 py-4 text-lg rounded-2xl " +
    "bg-[var(--bg-tertiary)] " +
    "border border-[var(--border-default)] " +
    "hover:border-[var(--border-strong)] " +
    "hover:bg-[var(--bg-elevated)] " +
    "focus:border-[var(--accent-primary)] " +
    "focus:shadow-[0_0_0_6px_var(--accent-glow),var(--shadow-glow)] " +
    "focus:bg-[var(--bg-elevated)]",
};

export const Input = forwardRef<HTMLInputElement, InputProps>(function Input(
  { variant = "default", leftIcon, rightIcon, error, label, helperText, className = "", ...rest },
  ref,
) {
  const base =
    "w-full text-[var(--text-primary)] placeholder:text-[var(--text-tertiary)] " +
    "outline-none transition-all duration-[var(--duration-fast)] " +
    "disabled:opacity-50 disabled:cursor-not-allowed";
  return (
    <div className="w-full">
      {label && (
        <label className="block mb-2 text-sm font-medium text-[var(--text-secondary)]">
          {label}
        </label>
      )}
      <div className="relative flex items-center">
        {leftIcon && (
          <span
            className="absolute left-4 text-[var(--text-secondary)] pointer-events-none"
            aria-hidden
          >
            {leftIcon}
          </span>
        )}
        <input
          ref={ref}
          className={`${base} ${variantClass[variant]} ${leftIcon ? "pl-12" : ""} ${rightIcon ? "pr-12" : ""} ${className}`}
          {...rest}
        />
        {rightIcon && (
          <span className="absolute right-4 text-[var(--text-secondary)] pointer-events-none">
            {rightIcon}
          </span>
        )}
      </div>
      {error && (
        <p className="mt-1 text-sm text-[var(--accent-error)]">{error}</p>
      )}
      {!error && helperText && (
        <p className="mt-1 text-sm text-[var(--text-tertiary)]">{helperText}</p>
      )}
    </div>
  );
});
