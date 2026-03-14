import * as React from 'react'
import { cva, type VariantProps } from 'class-variance-authority'
import { cn } from '@/lib/utils'

const badgeVariants = cva(
  "inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-medium transition-colors focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2 font-['JetBrains_Mono']",
  {
    variants: {
      variant: {
        default: 'border-transparent bg-primary/20 text-primary hover:bg-primary/30',
        secondary: 'border-transparent bg-secondary/20 text-secondary hover:bg-secondary/30',
        destructive: 'border-transparent bg-destructive/20 text-destructive hover:bg-destructive/30',
        outline: 'border-border/50 text-muted-foreground hover:border-primary/50 hover:text-primary',
        success: 'border-transparent bg-emerald-500/20 text-emerald-400 hover:bg-emerald-500/30',
      },
    },
    defaultVariants: {
      variant: 'default',
    },
  }
)

export interface BadgeProps extends React.HTMLAttributes<HTMLDivElement>, VariantProps<typeof badgeVariants> {}

function Badge({ className, variant, ...props }: BadgeProps) {
  return <div className={cn(badgeVariants({ variant }), className)} {...props} />
}

export { Badge, badgeVariants }
