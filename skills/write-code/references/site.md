# Site

## Screens

- Leave out a control on a screen that no scenario of this milestone or an earlier one uses, because it comes with the task that has its scenario.
- Send a field the API requires even when no scenario uses it, with the value that means it isn't used.

## API answers

- Read an API's answer with `astro/zod` into a type whose fields are camelCase. The API's JSON fields are snake_case, and the lint accepts a snake_case name only where the code reads a field, as in `answer.due_on`, not in a type or an object it declares.
Good:
```ts
import { z } from "astro/zod";

const bill = z.object({ name: z.string(), dueOn: z.string() });

export type Bill = z.infer<typeof bill>;

// Reads the API's answer, whose fields are snake_case, into the site's own names.
export const readBill = async (res: Response): Promise<Bill> => {
  const answer = z.record(z.string(), z.unknown()).parse(await res.json());
  return bill.parse({ name: answer.name, dueOn: answer.due_on });
};
```
Bad:
```ts
export interface Bill {
  name: string;
  due_on: string;
}
```

## Integration tests

- Put the site's integration tests in `site/integration/`, and have them serve what `astro build` made.
