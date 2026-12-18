import { useId, type ButtonHTMLAttributes, type InputHTMLAttributes, type ReactNode } from "react";
import ui from "./ui.module.css";
import { Icon, type IconName } from "./icons";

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

// Figma: Actions / Icon button. `label` is the accessible name.
export function IconButton({ icon, label, className, type = "button", ...props }:
  ButtonHTMLAttributes<HTMLButtonElement> & { icon: IconName; label: string }) {
  return <button type={type} className={[ui.iconButton, className].filter(Boolean).join(" ")} aria-label={label} title={label} {...props}><Icon name={icon} /></button>;
}

// Figma: Actions / Chip. Selected state uses aria-pressed.
export function Chip({ selected, className, type = "button", ...props }: ButtonHTMLAttributes<HTMLButtonElement> & { selected?: boolean }) {
  return <button type={type} className={[ui.chip, className].filter(Boolean).join(" ")} aria-pressed={selected} {...props} />;
}

// Figma: Inputs / Radio card.
export function RadioCard({ title, subtitle, icon, className, ...props }:
  Omit<InputHTMLAttributes<HTMLInputElement>, "type" | "title"> & { title: ReactNode; subtitle?: ReactNode; icon?: IconName }) {
  return (
    <label className={[ui.radioCard, className].filter(Boolean).join(" ")}>
      <input type="radio" {...props} />
      {icon && <Icon name={icon} size={22} />}
      <span className={ui.radioText}><strong>{title}</strong>{subtitle && <small>{subtitle}</small>}</span>
    </label>
  );
}

// Figma: Feedback / Alert.
export type Tone = "info" | "success" | "warning" | "danger";
const toneIcon: Record<Tone, IconName> = { info: "info", success: "checkCircle", warning: "warning", danger: "warning" };
export function Alert({ tone = "info", title, children, action, className }:
  { tone?: Tone; title: ReactNode; children?: ReactNode; action?: ReactNode; className?: string }) {
  return (
    <div className={[ui.alert, className].filter(Boolean).join(" ")} data-tone={tone} role={tone === "danger" ? "alert" : "status"}>
      <Icon name={toneIcon[tone]} size={22} />
      <div className={ui.alertText}><strong>{title}</strong>{children && <span>{children}</span>}</div>
      {action}
    </div>
  );
}

// Figma: Navigation / Flow bar with Step pills (back button, title, centred steps).
export function FlowBar({ title, onBack, backLabel = "ย้อนกลับ", steps, current, children }:
  { title: ReactNode; onBack: () => void; backLabel?: string; steps: string[]; current: number; children?: ReactNode }) {
  return (
    <header className={ui.flowBar}>
      <div className={ui.flowTitle}><IconButton icon="arrowLeft" label={backLabel} onClick={onBack} /><strong>{title}</strong></div>
      <ol className={ui.stepper} aria-label="ขั้นตอน">
        {steps.map((step, index) => {
          const state = index < current ? "done" : index === current ? "current" : "upcoming";
          return (
            <li key={step} aria-current={state === "current" ? "step" : undefined}>
              <span className={ui.step} data-state={state}>
                <span className={ui.stepBadge}>{state === "done" ? <Icon name="check" size={14} /> : index + 1}</span>
                <span className={ui.stepLabel}>{step}</span>
                {state === "done" && <span className={ui.srOnly}> (เสร็จแล้ว)</span>}
              </span>
            </li>
          );
        })}
      </ol>
      {children ?? <span />}
    </header>
  );
}
