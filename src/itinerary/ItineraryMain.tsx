import { useState } from 'react'
import '../index.css'
import Header from './Header'
import Menu from './Menu'

function Itinerary() {
  return (
    <div className='relative flex flex-row justify-between items-center' >
      <Menu />
      <Header />
    </div>
  )

}

export default Itinerary