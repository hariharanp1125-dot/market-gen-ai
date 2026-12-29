import type { HTMLAttributes } from 'react';
import { cn } from '@/lib';

export type CardVariant = 'default' | 'navy' | 'interactive';
export type CardPadding = 'none' | 'sm' | 'md' | 'lg';

export interface CardProps extends HTMLAttributes<HTMLDivElement> {
  variant?: CardVariant;
  padding?: CardPadding;
}

const variantClasses: Record<CardVariant, string> = {
  default:
    'bg-surface border border-deep-blue shadow-[0_2px_10px_rgba(23,19,58,0.04)]',
  navy: 'bg-surface-elevated/65 border border-deep-blue shadow-[0_1px_4px_rgba(109,40,217,0.04)]',
  interactive:
    'bg-surface border border-deep-blue shadow-[0_2px_8px_rgba(23,19,58,0.04)] transition-all duration-150 hover:border-lilac/60 hover:shadow-[0_6px_18px_rgba(109,40,217,0.09)]',
};

const paddingClasses: Record<CardPadding, string> = {
  none: 'p-0',
  sm: 'p-4',
  md: 'p-5',
  lg: 'p-6',
};

export function Card({
  variant = 'default',
  padding = 'md',
  className,
  children,
  ...props
}: CardProps) {
  return (
    <div
      className={cn(
        'w-full min-w-0 rounded-xl',
        variantClasses[variant],
        paddingClasses[padding],
        className,
      )}
      {...props}
    >
      {children}
    </div>
  );
}

export function CardHeader({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return <div className={cn('flex min-w-0 flex-col gap-1', className)} {...props} />;
}

export function CardTitle({ className, ...props }: HTMLAttributes<HTMLHeadingElement>) {
  return (
    <h3
      className={cn(
        'font-display text-[17px] font-semibold tracking-[-0.015em] text-text-primary',
        className,
      )}
      {...props}
    />
  );
}

export function CardDescription({ className, ...props }: HTMLAttributes<HTMLParagraphElement>) {
  return <p className={cn('text-xs leading-relaxed text-text-secondary', className)} {...props} />;
}

export function CardContent({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return <div className={cn('min-w-0 pt-4', className)} {...props} />;
}

export function CardFooter({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn(
        'mt-4 flex items-center justify-between border-t border-deep-blue pt-4',
        className,
      )}
      {...props}
    />
  );
}
