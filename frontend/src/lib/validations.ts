import { z } from "zod";

export const MAX_FILE_SIZE_MB = 25;
export const MAX_FILES = 10;
export const ALLOWED_EXTENSIONS = [".pdf", ".md", ".markdown", ".txt"];

export const fileValidationSchema = z.object({
  filename: z.string().min(1, "Filename is required"),
  size: z.number().positive("File is empty").max(MAX_FILE_SIZE_MB * 1024 * 1024, `Max ${MAX_FILE_SIZE_MB} MB`),
});

export function validateFile(file: File): { ok: boolean; error?: string } {
  const ext = "." + file.name.split(".").pop()?.toLowerCase();
  if (!ALLOWED_EXTENSIONS.includes(ext)) {
    return { ok: false, error: `Unsupported type "${ext}". Allowed: ${ALLOWED_EXTENSIONS.join(", ")}` };
  }
  const result = fileValidationSchema.safeParse({ filename: file.name, size: file.size });
  if (!result.success) return { ok: false, error: result.error.errors[0]?.message };
  return { ok: true };
}
