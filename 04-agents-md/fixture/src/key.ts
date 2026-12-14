import { slug } from './slug.ts'

// Existing cache keys preserve spaces as underscores.
export const key = (name: string) => slug(name).replaceAll(' ', '_')
