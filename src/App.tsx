import { useEffect, useState } from 'react'
import ItineraryMain from './itinerary/ItineraryMain.tsx'
import Quiz from './quiz/Quiz.tsx'

type Stage = 'quiz' | 'loading' | 'itinerary'

function Loading() {
  return (
    <div
      role="status"
      className="flex min-h-screen flex-col items-center justify-center gap-4"
    >
      <div className="h-12 w-12 animate-spin rounded-full border-4 border-gray-200 border-t-blue-600" />
      <p className="text-lg font-medium text-gray-700">Building your itinerary...</p>
    </div>
  )
}

export default function App() {
  const [stage, setStage] = useState<Stage>('quiz')

  useEffect(() => {
    if (stage !== 'loading') return
    const timer = setTimeout(() => setStage('itinerary'), 2500)
    return () => clearTimeout(timer)
  }, [stage])

  if (stage === 'loading') return <Loading />
  if (stage === 'itinerary') return <ItineraryMain />
  return <Quiz onComplete={() => setStage('loading')} />
}