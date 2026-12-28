import { useState } from "react";
import "../Quiz.css";
import "../../index.css";
import { DayPicker, type DateRange } from "@daypicker/react";
import "@daypicker/react/style.css";

function Dates() {

  const [range, setRange] = useState<DateRange | undefined>();

  return (
    <div className="question">

      {/* question text */}
      <h2>When are your travel dates?</h2>

      {/* calender */}
      <DayPicker
        animate
        mode="range" min={1}
        selected={range}
        onSelect={setRange}
      />

    </div>
  );
}

export default Dates;
