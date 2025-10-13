
import React from 'react';

export const Header: React.FC = () => {
  return (
    <header className="text-center flex flex-col sm:flex-row items-center justify-center gap-4 sm:gap-6">
      <img
        src="https://storage.googleapis.com/generative-ai-pro-project-assets/2290432a-14d1-412e-a28a-c603b5f92261.png"
        alt="AI Studio Pakistan"
        className="w-24 h-24 sm:w-32 sm:h-32 rounded-full object-cover border-4 border-green-400 shadow-lg"
      />
      <div>
        <h1 className="text-3xl md:text-4xl font-bold text-white tracking-tight">
          پاکستانی فیشن پرامپٹ جنریٹر
        </h1>
        <p className="text-green-200 mt-1 md:text-lg">
          Pakistani Fashion Prompt Generator
        </p>
      </div>
    </header>
  );
};
