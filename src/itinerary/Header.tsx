import { useState } from 'react'
import '../index.css'

function Header() {
    return (
        <div className='fixed top-0 right-0 z-10 flex flex-col h-40 w-4/5 items-right justify-center bg-sky-200 px-6'>
            <h1>5 Day Japan Trip</h1>
            <h3> 11 Dec 26' to 31 Dec 26'</h3>
        </div>
    )

}

export default Header