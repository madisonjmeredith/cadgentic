#!/usr/bin/perl
# Usage: added-comments.pl [base-ref]. Prints path:line: text for each comment line the change adds.
use strict;
use warnings;

my $root = `git rev-parse --show-toplevel 2>/dev/null`;
chomp $root;
die "Not inside a git repository.\n" unless $root;
chdir $root or die "Can't enter $root\n";

my $base;
if (@ARGV) {
    $base = `git merge-base \Q$ARGV[0]\E HEAD 2>/dev/null`;
    chomp $base;
    die "Can't find a merge-base with $ARGV[0].\n" unless $base;
} else {
    $base = system('git rev-parse --verify -q HEAD >/dev/null') == 0
          ? 'HEAD' : '4b825dc642cb6eb9a060e54bf8d69288fbee4904';
}

my $directive = qr{eslint|prettier-ignore|stylelint-|\@ts-|phpcs:|phpstan|psalm|noinspection|istanbul\signore|
                   c8\signore|rubocop:|noqa|pylint:|type:\s*ignore|fmt:\s*(on|off)|theme-check-(dis|en)able|
                   \@license|\@preserve|^\s*/\*!|webpackChunkName|\@vite-ignore|^\s*\#!|-\*-\s*coding}x;

my @blocks = (
    [qr{^\s*/\*(.*)},                     qr{\*/}],
    [qr{^\s*<!--(.*)},                    qr{-->}],
    [qr{^\s*\{%-?\s*comment\s*-?%\}(.*)}, qr{endcomment}],
    [qr{^\s*\{\{!?--(.*)},                qr{--\}\}}],
    [qr{^\s*\{#(.*)},                     qr{#\}}],
);
my @docstrings = ([qr{^\s*[rRuU]?"""(.*)}, qr{"""}], [qr{^\s*[rRuU]?'''(.*)}, qr{'''}]);
my $trailing_hash  = qr{^(|sh|bash|zsh|fish|py|pyi|rb|rake|pl|pm|yml|yaml|toml|ini|cfg|conf|env|r|ex|exs|tf|hcl|ps1|mk)$};
my $trailing_slash = qr{^(js|mjs|cjs|jsx|ts|tsx|mts|cts|vue|svelte|astro|php|phtml|scss|sass|less|c|h|cc|cpp|hpp|cs|java|
                          kt|kts|go|rs|swift|dart|scala|groovy|gradle|jsonc|json5|liquid|html|htm|twig)$}x;
my $strings = qr{"[^"\\]*(?:\\.[^"\\]*)*"|'[^'\\]*(?:\\.[^'\\]*)*'|`[^`\\]*(?:\\.[^`\\]*)*`};

my ($file, $hash_ok, $slash_ok, $trailer, @openers, @triple_quotes, $in_block, $closer, $in_string);

sub skip_file {
    my $f = shift;
    return $f =~ m{\.(md|markdown|mdx|txt|json|lock|csv|svg|xml|log|map)$}i
        || $f =~ m{\.min\.|(^|/)(node_modules|vendor|dist)/};
}

sub set_file {
    $file = shift;
    my ($ext) = $file =~ m{\.([^./]+)$};
    $ext = lc($ext // '');
    $hash_ok  = $ext !~ /^(css|scss|less)$/;
    $slash_ok = $ext ne 'css';
    $trailer  = $ext =~ $trailing_hash ? qr{#} : $ext =~ $trailing_slash ? qr{//} : undef;
    @openers = (@blocks, $ext eq 'py' ? @docstrings : ());
    @triple_quotes = $ext eq 'py' ? map { $_->[1] } @docstrings : ();
    $in_block = 0;
}

sub is_comment {
    my $l = shift;
    if ($in_block) {
        $in_block = 0 if $l =~ $closer;
        return !$in_string;
    }
    for (@openers) {
        my ($open, $close) = @$_;
        my ($rest) = $l =~ $open or next;
        ($closer, $in_string) = ($close, 0);
        $in_block = $rest !~ $closer;
        return 1;
    }
    return 1 if $slash_ok && $l =~ m{^\s*//};
    return 1 if $hash_ok && $l =~ /^\s*#+(\s|$)/;
    for my $q (@triple_quotes) {
        next unless (() = $l =~ /$q/g) % 2;
        ($in_block, $closer, $in_string) = (1, $q, 1);
        return 0;
    }
    return 1 if $trailer && $l =~ /$trailer\s/ && ($l =~ s/$strings//gr) =~ /\s$trailer\s/;
    return 1 if $l =~ m{^\s*(--\s|\{%-?\s*#|\*(\s|/|$))};
    return 1 if $l =~ /<!--/ && ($l =~ s/$strings//gr) =~ /<!--/;
    return 0;
}

sub report {
    my ($n, $l) = @_;
    return if $l =~ $directive || $l !~ /[A-Za-z]/ || $l =~ /^\s*\{%-?\s*(end)?comment\s*-?%\}\s*$/;
    (my $t = $l) =~ s/^\s+|\s+$//g;
    $t = substr($t, 0, 157) . '...' if length $t > 160;
    print "$file:$n: $t\n";
}

sub scan {
    my ($f, $added) = @_;
    return if -l $f;
    set_file($f);
    open my $fh, '<', $f or return;
    while (my $l = <$fh>) {
        chomp $l;
        report($., $l) if is_comment($l) && (!$added || $added->{$.});
    }
}

my (%added, $path);
open my $diff, '-|', 'git', '-c', 'core.quotePath=false', 'diff', '--unified=0', '--no-prefix', '--no-color', '--no-ext-diff',
    $base, '--' or die "git diff failed\n";
while (<$diff>) {
    if (/^\+\+\+ (.*?)\t?$/) { $path = $1 }
    elsif (/^@@ -\S+ \+(\d+)(?:,(\d+))?/) { $added{$path}{$_} = 1 for $1 .. $1 + ($2 // 1) - 1 }
}
close $diff;

scan($_, $added{$_}) for grep { !skip_file($_) } sort keys %added;
for my $f (split /\0/, `git ls-files --others --exclude-standard -z`) {
    scan($f) unless skip_file($f) || -B $f;
}
