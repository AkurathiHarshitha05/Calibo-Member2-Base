import { forwardRef } from "react";

export const DatePicker = forwardRef(({ className = "", ...props }, ref) => (
  <input ref={ref} type="date" className={`input ${className}`} {...props} />
));

DatePicker.displayName = "DatePicker";