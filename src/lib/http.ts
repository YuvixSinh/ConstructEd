import { ZodError } from "zod";
import { AppError } from "@/lib/contracts";

export async function respond(action: () => unknown | Promise<unknown>): Promise<Response> {
  try {
    return Response.json(await action());
  } catch (error) {
    if (error instanceof AppError)
      return Response.json(
        { error: { code: error.code, message: error.message } },
        { status: error.status },
      );
    if (error instanceof ZodError || error instanceof SyntaxError)
      return Response.json(
        { error: { code: "INVALID_INPUT", message: "Check the submitted fields and try again." } },
        { status: 400 },
      );
    return Response.json(
      {
        error: {
          code: "UNAVAILABLE",
          message: "The request could not be completed. Please retry.",
        },
      },
      { status: 500 },
    );
  }
}
export type IdContext = { params: Promise<{ id: string }> };
