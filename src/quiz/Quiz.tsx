import { useState } from 'react'
import './Quiz.css'
import Destination from './questions/Destination';
import Dates from './questions/Dates';
import People from './questions/People';
import Budget from './questions/Budget';

const questions = [Destination, Dates, People, Budget]

type QuizProps = {
  onComplete: () => void
}

function Quiz({ onComplete }: QuizProps) {

  const [current, setCurrent] = useState(0);
  const lastQuestion = current === questions.length - 1;

  const CurrentQuestion = questions[current];

  const handleNext = () => {
    if (lastQuestion) {
      onComplete();
    } else {
      setCurrent(current + 1);
    }
  }

  return (
    <div className='flex min-h-screen flex-col items-center justify-center gap-32'>
      <CurrentQuestion />
      <button className='button' onClick={handleNext}>
        {lastQuestion ? 'create itinerary' : 'next'}
      </button>
    </div>
  )

}

export default Quiz