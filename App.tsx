
import React, { useState, useCallback } from 'react';
import { Header } from './components/Header';
import { PromptForm } from './components/PromptForm';
import { PromptDisplay } from './components/PromptDisplay';
import { Loader } from './components/Loader';
import type { FormState } from './types';
import { generatePrompt } from './services/geminiService';

const App: React.FC = () => {
  const [formState, setFormState] = useState<FormState>({
    category: 'Man',
    age: '25',
    aspectRatio: '9:16',
  });
  const [generatedPrompt, setGeneratedPrompt] = useState<string>('');
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const handleFormChange = useCallback((e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    const { name, value } = e.target;
    setFormState(prevState => ({
      ...prevState,
      [name]: value,
    }));
  }, []);

  const handleSubmit = useCallback(async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setIsLoading(true);
    setError(null);
    setGeneratedPrompt('');

    try {
      const basePrompt = await generatePrompt(formState.category, formState.age);
      const finalPrompt = `${basePrompt}, ultrarealistic, cinematic quality, 8k, use reference photo for face, signature; AI STUDIO PAKISTAN on left bottom corner --ar ${formState.aspectRatio}`;
      setGeneratedPrompt(finalPrompt);
    } catch (err) {
      setError('Failed to generate prompt. Please try again.');
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  }, [formState]);

  return (
    <div className="min-h-screen w-full bg-gradient-to-br from-[#00401A] via-[#14532D] to-gray-200 text-white font-sans p-4 sm:p-6 lg:p-8 flex items-center justify-center">
      <main className="w-full max-w-4xl mx-auto bg-black bg-opacity-40 backdrop-blur-lg rounded-2xl shadow-2xl overflow-hidden">
        <div className="p-6 md:p-10">
          <Header />
          <div className="mt-8 grid grid-cols-1 md:grid-cols-2 gap-8 items-start">
            <PromptForm 
              formState={formState}
              onFormChange={handleFormChange}
              onSubmit={handleSubmit}
              isLoading={isLoading}
            />
            <div className="flex flex-col space-y-4">
              {isLoading && <Loader />}
              {error && <div className="bg-red-500 bg-opacity-50 border border-red-700 text-red-100 px-4 py-3 rounded-lg text-center">{error}</div>}
              {generatedPrompt && <PromptDisplay prompt={generatedPrompt} />}
            </div>
          </div>
        </div>
      </main>
    </div>
  );
};

export default App;
