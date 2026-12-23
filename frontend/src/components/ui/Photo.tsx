type Props = { name: string; alt: string; className?: string; priority?: boolean };

export function Photo({ name, alt, className = "", priority = false }: Props) {
  return (
    <img
      src={`/photos/${name}.webp`}
      alt={alt}
      loading={priority ? "eager" : "lazy"}
      fetchPriority={priority ? "high" : "auto"}
      decoding="async"
      className={`size-full object-cover ${className}`}
    />
  );
}
