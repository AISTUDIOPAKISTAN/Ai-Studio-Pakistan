
import React from 'react';
import type { PromptFormProps } from '../types';
import { CATEGORIES, ASPECT_RATIOS } from '../constants';

const FormLabel: React.FC<{ htmlFor: string; urdu: string; english: string }> = ({ htmlFor, urdu, english }) => (
    <label htmlFor={htmlFor} className="block text-sm font-medium text-green-200 mb-2">
        <span className="font-bold text-base">{urdu}</span> / {english}
    </label>
);

const SelectInput: React.FC<{ name: string; value: string; onChange: (e: React.ChangeEvent<HTMLSelectElement>) => void; options: string[] }> = ({ name, value, onChange, options }) => (
    <select
        id={name}
        name={name}
        value={value}
        onChange={onChange}
        className="w-full bg-gray-900 bg-opacity-70 border border-gray-600 rounded-md shadow-sm py-2 px-3 text-white focus:outline-none focus:ring-2 focus:ring-green-400 focus:border-green-400 transition"
    >
        {options.map(option => (
            <option key={option} value={option}>{option}</option>
        ))}
    </select>
);

const NumberInput: React.FC<{ name: string; value: string; onChange: (e: React.ChangeEvent<HTMLInputElement>) => void; }> = ({ name, value, onChange }) => (
    <input
        type="number"
        id={name}
        name={name}
        value={value}
        onChange={onChange}
        min="1"
        max="120"
        className="w-full bg-gray-900 bg-opacity-70 border border-gray-600 rounded-md shadow-sm py-2 px-3 text-white focus:outline-none focus:ring-2 focus:ring-green-400 focus:border-green-400 transition"
    />
);


export const PromptForm: React.FC<PromptFormProps> = ({ formState, onFormChange, onSubmit, isLoading }) => {
  return (
    <form onSubmit={onSubmit} className="space-y-6">
      <div>
        <FormLabel htmlFor="category" urdu="کیٹیگری" english="Category" />
        <SelectInput name="category" value={formState.category} onChange={onFormChange} options={CATEGORIES} />
      </div>

      <div>
        <FormLabel htmlFor="age" urdu="عمر" english="Age" />
        <NumberInput name="age" value={formState.age} onChange={onFormChange} />
      </div>

      <div>
        <FormLabel htmlFor="aspectRatio" urdu="پہلو کا تناسب" english="Aspect Ratio" />
        <SelectInput name="aspectRatio" value={formState.aspectRatio} onChange={onFormChange} options={ASPECT_RATIOS} />
      </div>

      <div>
        <button
          type="submit"
          disabled={isLoading}
          className="w-full flex justify-center items-center py-3 px-4 border border-transparent rounded-md shadow-sm text-base font-medium text-white bg-green-600 hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-offset-gray-800 focus:ring-green-500 disabled:bg-gray-500 disabled:cursor-not-allowed transition-colors duration-300"
        >
          {isLoading ? 'Generating...' : 'Generate Prompt'}
        </button>
      </div>
    </form>
  );
};
