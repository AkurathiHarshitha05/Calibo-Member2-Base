import { forwardRef } from "react";

export const Form = forwardRef(({ children, onSubmit, className = "", ...props }, ref) => (
  <form ref={ref} onSubmit={onSubmit} className={`form-grid ${className}`} {...props}>
    {children}
  </form>
));

Form.displayName = "Form";