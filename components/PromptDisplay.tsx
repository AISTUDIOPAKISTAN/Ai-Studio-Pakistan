
import React, { useState, useCallback } from 'react';
import type { PromptDisplayProps } from '../types';

export const PromptDisplay: React.FC<PromptDisplayProps> = ({ prompt }) => {
  const [copied, setCopied] = useState(false);

  const handleCopy = useCallback(() => {
    navigator.clipboard.writeText(prompt).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    });
  }, [prompt]);

  return (
    <div className="bg-gray-900 bg-opacity-70 border border-gray-700 p-4 rounded-lg relative transition-all duration-300 ease-in-out">
      <h3 className="text-lg font-semibold text-green-300 mb-2">Generated Prompt</h3>
      <p className="text-gray-200 whitespace-pre-wrap break-words">{prompt}</p>
      <button
        onClick={handleCopy}
        className="absolute top-3 right-3 bg-green-600 hover:bg-green-700 text-white font-bold py-1 px-3 rounded-md text-sm transition-all duration-200 flex items-center gap-2"
      >
        <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
        </svg>
        {copied ? 'Copied!' : 'Copy'}
      </button>
    </div>
  );
};
