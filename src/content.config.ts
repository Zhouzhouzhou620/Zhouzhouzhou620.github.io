import { defineCollection, z } from "astro:content";
import { glob } from "astro/loaders";

const blog = defineCollection({
  loader: glob({ pattern: "**/*.md", base: "./src/content/blog" }),
  schema: z.object({
    title: z.string(),
    date: z.date(),
    updated: z.date().optional(),
    tags: z.array(z.string()).default([]),
    category: z.string().optional(),
    summary: z.string(),
    draft: z.boolean().default(false),
  }),
});

const garden = defineCollection({
  loader: glob({ pattern: "**/*.md", base: "./src/content/garden" }),
  schema: z.object({
    title: z.string(),
    created: z.date(),
    updated: z.date(),
    tags: z.array(z.string()).default([]),
    status: z.enum(["seedling", "growing", "evergreen"]),
    summary: z.string(),
    related: z.array(z.string()).default([]),
  }),
});

export const collections = { blog, garden };
