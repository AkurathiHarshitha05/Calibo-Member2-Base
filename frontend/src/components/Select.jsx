import { forwardRef } from "react";

export const Select = forwardRef(({ children, className = "", ...props }, ref) => (
  <select ref={ref} className={`select ${className}`} {...props}>
    {children}
  </select>
));

Select.displayName = "Select";