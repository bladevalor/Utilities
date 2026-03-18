#include <filesystem>
#include <iostream>
#include <ostream>
#include <string>
#include <vector>

// TagLib includes
#include <taglib/fileref.h>

namespace fs = std::filesystem;

void usage() {
   std::cout << R"(
Usage: mp4edit_title [OPTIONS] [PATH]...

A tool to forge metadata titles for video files.

Arguments:
  [PATH]...       File(s) or directory(s) to process. If a directory is 
                  provided, all supported files within it are processed.

Options:
  --help          Show this message.

Examples:
  mp4edit_title movie.mkv
  mp4edit_title /media/library/
  mp4edit_title ./season_01/ ./movies/
)" << std::endl;
}

void process_file(const fs::path &filepath) {
   TagLib::FileRef mp4_file(filepath.c_str());

   if (mp4_file.isNull()) {
      std::cerr << filepath.filename() << " is not a valid mp4 file\n";
   }
   mp4_file.tag()->setTitle(filepath.stem().string());
   mp4_file.save();
}

int main(int argc, char *argv[]) {
   if (argc < 2) {
      usage();
      return 1;
   }

   std::vector<fs::path> targets;
   for (int i = 1; i < argc; ++i) {
      std::string arg = argv[i];
      if (arg == "--help" || arg == "-h") {
         usage();
         return 0;
      }
      targets.push_back(fs::path(arg));
   }

   for (const auto &target : targets) {
      if (!fs::exists(target)) {
         std::cerr << "Error: Target '" << target << "' does not exist."
                   << std::endl;
         continue;
      }

      if (fs::is_directory(target)) {
         // Recursive directory iteration (like your fd call)
         for (const auto &entry : fs::recursive_directory_iterator(target)) {
            if (entry.is_regular_file()) {
               process_file(entry.path());
            }
         }
      } else if (fs::is_regular_file(target)) {
         process_file(target);
      }
   }

   return 0;
}
