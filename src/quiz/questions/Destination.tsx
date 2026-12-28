import { useState } from "react";
import "../Quiz.css";
import { countries } from "../options/countries";
import "../../index.css";
import { X } from "lucide-react";

function Destination() {
  const [search, setSearch] = useState("");
  const [selected, setSelected] = useState<string[]>([]);

  //removes spacing + all lowercase
  const term = search.trim().toLowerCase();
  //check if searched country is in list and alos if it already exist in the list
  const results = countries.filter((country) => country.toLowerCase().includes(term) && !selected.includes(country))

  const addCountry = (country: string) => {
    setSelected([...selected, country]);
    setSearch("")
  };
  const removeCountry = (country: string) => {
    // filter by if it is the removed country or not
    setSelected(selected.filter((c) => c !== country))
  };

  return (
    <div className="question">
      {/* question text */}
      <h2>Where are you headed?</h2>

      {/* search bar */}
      <input
        type="text"
        placeholder="Add a country"
        aria-label="Search destinations"
        className="search-bar"
        value={search}
        onChange={(e) => setSearch(e.target.value)}
      />

      {/* list */}
      {term && (
        <ul className="list">
          {results.map((country) => (
            <li key={country}>
              <button
                type="button"
                onClick={() => addCountry(country)}
                className="w-full px-4 py-2 text-left hover:bg-sky-50"
              >
                {country}
              </button>
            </li>
          ))}
          {results.length === 0 && (
            <li className="px-4 py-2 text-gray-500">No results</li>
          )}
        </ul>
      )}

      {/* cards */}
      <div className="grid w-full grid-cols-3 gap-6 p-6">
        {selected.map((country) => (
          <div key={country} className="card">
            <p>{country}</p>
            <button
              type="button"
              aria-label={`Remove ${country}`}
              onClick={() => removeCountry(country)}
            >
              <X aria-hidden="true" className="size-4" />
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}

export default Destination;
