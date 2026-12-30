// Check this task: node check.mjs <work folder> <folder for the screenshots>. Prints passed/total.
import { checkMotion } from "../shared/motion.mjs";

await checkMotion(["Minutes to build the same app", "Cloud", "Small local", "Big local"]);
