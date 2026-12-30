// Check this task: node check.mjs <work folder> <folder for the screenshots>. Prints passed/total.
import { checkMotion } from "../shared/motion.mjs";

await checkMotion(["Build It For $0", "193", "Tested, not promised"]);
