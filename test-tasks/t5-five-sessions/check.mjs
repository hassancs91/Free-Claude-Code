// Check this task: node check.mjs <work folder> <folder for the screenshot> [session, 1 to 5]. Prints passed/total.
import { checkBoard } from "../shared/board.mjs";

const [work, shots, session = "5"] = process.argv.slice(2);
await checkBoard(Number(session), work, shots);
