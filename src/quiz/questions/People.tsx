import { useState } from "react";
import "../Quiz.css";
import "../../index.css";
import { Plus, Minus } from "lucide-react";

function Counter({ label, value, min, onChange }: CounterProps) {
    const buttonStyle =
        "flex h-10 w-10 items-center justify-center rounded-full border border-gray-300 hover:bg-gray-100 disabled:cursor-not-allowed disabled:opacity-40";

    return (
        <div className="flex w-full max-w-sm items-center justify-between py-3">
            <h4>{label}</h4>

            <div className="flex items-center gap-4">
                <button
                    type="button"
                    className={buttonStyle}
                    onClick={() => onChange(value - 1)}
                    disabled={value <= min}
                    aria-label={`Remove one from ${label}`}
                >
                    <Minus size={18} />
                </button>

                <span className="w-6 text-center" aria-live="polite">
                    {value}
                </span>

                <button
                    type="button"
                    className={buttonStyle}
                    onClick={() => onChange(value + 1)}
                    aria-label={`Add one to ${label}`}
                >
                    <Plus size={18} />
                </button>
            </div>
        </div>
    );
}


function People() {
    const [adults, setAdults] = useState(1);
    const [children, setChildren] = useState(0);

    return (
        <div className="question">

            {/* question text */}
            <h2>How many people are there in the trip?</h2>

            {/* people counter */}
            <Counter label="Adults" value={adults} min={1} onChange={setAdults} />
            <Counter label="Children" value={children} min={0} onChange={setChildren} />

        </div>
    );
}

export default People;
