# Concatenate the two stylesheets into one render-blocking request.
Jekyll::Hooks.register :site, :post_write do |site|
  dir = File.join(site.dest, "assets", "css")
  parts = %w[main.css site.css].map { |f| File.read(File.join(dir, f)) }
  File.write(File.join(dir, "all.css"), parts.join("\n"))
end
