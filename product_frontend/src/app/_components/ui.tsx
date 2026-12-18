import { useId, type ButtonHTMLAttributes, type InputHTMLAttributes, type ReactNode } from "react";
import ui from "./ui.module.css";

// Figma: Actions / Button (md) and Button Small (sm).
export type ButtonVariant = "primary" | "secondary" | "ghost" | "danger";
export type ButtonSize = "md" | "sm";

/** Class for links styled as buttons (`<Link className={buttonClass("secondary")}>`). */
export function buttonClass(variant: ButtonVariant = "primary", size: ButtonSize = "md", className?: string) {
  return [ui.button, ui[variant], size === "sm" && ui.sm, className].filter(Boolean).join(" ");
}

export function Button({ variant, size, className, type = "button", ...props }:
  ButtonHTMLAttributes<HTMLButtonElement> & { variant?: ButtonVariant; size?: ButtonSize }) {
  return <button type={type} className={buttonClass(variant, size, className)} {...props} />;
}

// Figma: Inputs / Text field. `error` replaces `helper` and marks the input invalid.
export function TextField({ label, prefix, suffix, helper, error, className, ...props }:
  Omit<InputHTMLAttributes<HTMLInputElement>, "prefix"> &
  { label: ReactNode; prefix?: ReactNode; suffix?: ReactNode; helper?: ReactNode; error?: ReactNode }) {
  const id = useId();
  const note = error || helper;
  const classes = [ui.field, error && ui.invalid, props.disabled && ui.disabled, className].filter(Boolean).join(" ");
  return (
    <label className={classes}>
      <span className={ui.label}>{label}</span>
      <span className={ui.control}>
        {prefix && <span className={ui.affix}>{prefix}</span>}
        <input className={ui.input} aria-invalid={error ? true : undefined} aria-describedby={note ? id : undefined} {...props} />
        {suffix && <span className={ui.affix}>{suffix}</span>}
      </span>
      {note && <span id={id} className={ui.helper}>{note}</span>}
    </label>
  );
}
