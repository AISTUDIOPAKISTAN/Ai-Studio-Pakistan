
export interface FormState {
  category: string;
  age: string;
  aspectRatio: string;
}

export interface PromptFormProps {
  formState: FormState;
  onFormChange: (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => void;
  onSubmit: (e: React.FormEvent<HTMLFormElement>) => void;
  isLoading: boolean;
}

export interface PromptDisplayProps {
  prompt: string;
}
