import { CheckCircle, Play, Users } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'

interface Challenge {
  id: string
  name: string
  category: string
  score: number
  solves: number
}

interface ChallengeCardProps {
  challenge: Challenge
  solved: boolean
  onStart: () => void
  loading?: boolean
}

const categoryColors: Record<string, string> = {
  web: 'bg-blue-500',
  pwn: 'bg-red-500',
  reverse: 'bg-purple-500',
  misc: 'bg-green-500',
  crypto: 'bg-yellow-500',
}

export function ChallengeCard({ challenge, solved, onStart, loading }: ChallengeCardProps) {
  return (
    <Card className={cn('transition-all hover:shadow-lg', solved && 'border-green-500 bg-green-500/5')}>
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <Badge className={cn('text-white', categoryColors[challenge.category] || 'bg-gray-500')}>
            {challenge.category}
          </Badge>
          {solved && <CheckCircle className="h-5 w-5 text-green-500" />}
        </div>
        <CardTitle className="text-lg">{challenge.name}</CardTitle>
      </CardHeader>

      <CardContent className="pb-3">
        <div className="flex items-center justify-between text-sm">
          <span className="text-2xl font-bold text-primary">{challenge.score}</span>
          <div className="flex items-center gap-1 text-muted-foreground">
            <Users className="h-4 w-4" />
            <span>{challenge.solves} 解出</span>
          </div>
        </div>
      </CardContent>

      <CardFooter>
        <Button className="w-full" onClick={onStart} disabled={loading || solved} variant={solved ? 'secondary' : 'default'}>
          {solved ? (
            <>
              <CheckCircle className="mr-2 h-4 w-4" />
              已解出
            </>
          ) : (
            <>
              <Play className="mr-2 h-4 w-4" />
              开始挑战
            </>
          )}
        </Button>
      </CardFooter>
    </Card>
  )
}
