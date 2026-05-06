export function cx(...classes: Array<string | false | null | undefined>): string {
  return classes.filter(Boolean).join(" ");
}

export const REPO_URL = "https://github.com/Mohit-5899/auto-resume-builder";
export const RESUME_PDF = "/resume-sample.pdf";
export const PROFILE = {
  github: "https://github.com/Mohit-5899",
  linkedin: "https://www.linkedin.com/in/mohit-mandawat/",
  huggingface: "https://huggingface.co/Mohit5899",
  email: "mohitmandawat16@gmail.com",
};
