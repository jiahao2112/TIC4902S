import { useState } from "react";
import "../Quiz.css";
import "../../index.css";
import { Minus, Plus, DollarSign, CircleAlert } from "lucide-react";

//in units of 100 cause, ya 
const STEP = 100;
const TIERS = ["Budget", "Mid-range", "Luxury"];
const CATEGORIES = ["Accommodation", "Activities", "Food", "Transport"];

function Budget() {
    const [budget, setBudget] = useState("");
    const [tiers, setTiers] = useState<Record<string, string>>({});

    const amount = Number(budget);
    //valid if 1. is not blank (test string) 2. is in units of 100 (test int) 3.amount >0 (test int)
    const isValid = budget !== "" && amount % 100 == 0 && amount > 0;
    const showError = budget !== "" && !isValid;


    //when user inputs something...
    const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        const value = e.target.value
        if (/^\d*$/.test(value)) setBudget(value);
    }

    //round of to nearest 100 (for buttons)
    // const decrease = () =>
    //     setBudget(String(Math.max(STEP, Math.ceil(amount / STEP) * STEP - STEP)));
    // const increase = () =>
    //     setBudget(String(Math.floor(amount / STEP) * STEP + STEP));

    //when user picks a tier, update that category and keep the rest
    const selectTier = (category: string, tier: string) => {
        setTiers((prev) => ({ ...prev, [category]: tier }));
    };

    return (
        <div className="question">

            {/* question text */}
            <h2>What is your total budget?</h2>

            {/* budget in units of 100s*/}
            <div className="relative inline-block">
                <DollarSign
                    className="pointer-events-none absolute left-2 top-1/2 h-5 w-5 -translate-y-1/2 text-gray-500"
                    aria-hidden="true"
                />
                <input
                    type="text"
                    inputMode="numeric"
                    value={budget}
                    onChange={handleChange}
                    placeholder="0"
                    aria-label="Budget in dollars"
                    aria-describedby="budget-hint"
                    aria-invalid={showError}
                    className="rounded p-2 pl-8 outline-2 outline-black"
                />
            </div>

            {CATEGORIES.map((category) => (
                <div key={category}>
                    <h2>What's your budget for {category.toLowerCase()}?</h2>
                    <div className="flex flex-row items-center justify-between gap-2">
                        {TIERS.map((tier) => (
                            <button
                                key={tier}
                                type="button"
                                onClick={() => selectTier(category, tier)}
                                aria-pressed={tiers[category] === tier}
                                className={`card ${tiers[category] === tier ? "bg-blue-600! text-white!" : ""
                                    }`}
                            >
                                {tier}
                            </button>
                        ))}
                    </div>
                </div>

            ))
            }
        </div>
    );
}

export default Budget;
