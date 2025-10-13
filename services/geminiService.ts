
import { GoogleGenAI } from "@google/genai";

const ai = new GoogleGenAI({ apiKey: process.env.API_KEY as string });

export async function generatePrompt(category: string, age: string): Promise<string> {
  const promptForGemini = `
    Generate a highly detailed, creative, and visually rich prompt for an AI image generator. The subject is a ${age}-year-old ${category}.
    The theme is modern Pakistani fashion, culture, and viral niches.
    Describe the setting in vivid detail (e.g., a bustling bazaar in old Lahore, a chic cafe in Islamabad, a traditional wedding ceremony, a serene mountainous landscape in Hunza).
    Describe the attire with intricate details: specify the type of clothing (e.g., shalwar kameez, sherwani, lehenga choli, modern fusion wear), the fabric (silk, cotton, chiffon), the colors, and any embroidery or patterns.
    Describe the mood and atmosphere (e.g., festive and celebratory, elegant and sophisticated, casual and trendy, mysterious and dramatic).
    Describe the lighting (e.g., golden hour sunlight, dramatic studio lighting, neon city lights, soft natural light).
    Focus on creating a prompt that captures the essence of contemporary Pakistani aesthetics.
    Do not include technical parameters like aspect ratio, quality settings, or signature instructions in your response. Just provide the creative description.
  `;
  
  try {
    const response = await ai.models.generateContent({
      model: 'gemini-2.5-flash',
      contents: promptForGemini,
      config: {
        temperature: 0.9,
      }
    });
    return response.text;
  } catch (error) {
    console.error("Error generating prompt with Gemini:", error);
    throw new Error("API call failed");
  }
}
