#!/usr/bin/perl
# Usage: stale-comments.pl <out-dir> [path...]. Writes batches of comments whose code changed after them.
use strict;
use warnings;
use Cwd qw(abs_path);

my $BULK  = 50;
my $BATCH = 100;

my $out = shift or die "Usage: stale-comments.pl <out-dir> [path...]\n";
-d $out or mkdir $out or die "Can't create $out\n";
$out = abs_path($out);

my $root = `git rev-parse --show-toplevel 2>/dev/null`;
chomp $root;
die "Not inside a git repository.\n" unless $root;
chomp(my $email = lc `git config user.email`);
my ($domain) = $email =~ /@(\S+)/;
die "No user.email set.\n" unless $domain;
my $webmail = $domain =~ /^(gmail|googlemail|outlook|hotmail|live|msn|yahoo|icloud|me|mac|aol|proton|protonmail|pm|fastmail|hey|gmx|zoho|yandex)\.[a-z.]+$|(^|\.)users\.noreply\.github\.com$/;

my @files;
{
    open my $ls, '-|', 'git', 'ls-files', '--full-name', '-z', '--', (@ARGV ? @ARGV : ':/') or die "git ls-files failed\n";
    local $/ = "\0";
    while (<$ls>) { chomp; push @files, $_ }
}
chdir $root or die "Can't enter $root\n";

my $directive = qr{eslint|prettier-ignore|stylelint-|\@ts-|phpcs:|phpstan|psalm|noinspection|istanbul\signore|
                   c8\signore|rubocop:|noqa|pylint:|type:\s*ignore|fmt:\s*(on|off)|theme-check-(dis|en)able|
                   \@license|\@preserve|^\s*/\*!|webpackChunkName|\@vite-ignore|^\s*\#!|-\*-\s*coding}x;
my $marker = qr{^\s*(?:/\*+|\*+/?|//+|\#+|<!--|-->|\{%-?\s*(?:end)?comment\s*-?%\}|\{%-?\s*\#|\{\{!?--|--\}\}|\{\#|\#\}|--)\s*};
my $knockout = qr{^\s*<!--\s*/?ko\b};

my ($file, $hash_ok, $slash_ok, $in_block, $closer);

sub skip_file {
    my $f = shift;
    return $f =~ m{\.(md|markdown|mdx|txt|json|lock|csv|svg|xml|log|map|sql)$}i
        || $f =~ m{\.min\.|(^|/)(node_modules|vendor|dist)/};
}

sub set_file {
    $file = shift;
    my ($ext) = $file =~ m{\.([^./]+)$};
    $ext = lc($ext // '');
    $hash_ok  = $ext !~ /^(css|scss|less)$/;
    $slash_ok = $ext ne 'css';
    $in_block = 0;
}

sub is_comment {
    my $l = shift;
    if ($in_block) {
        $in_block = 0 if $l =~ $closer;
        return 1;
    }
    if ($l =~ m{^\s*(/\*|<!--|\{%-?\s*comment\s*-?%\}|\{\{!?--|\{#)}) {
        my $o = $1;
        $closer = $o =~ m{^/} ? qr{\*/} : $o =~ /^</ ? qr{-->}
                : $o =~ /comment/ ? qr{endcomment} : $o =~ /^\{\{/ ? qr{--\}\}} : qr{#\}};
        (my $rest = $l) =~ s{^\s*\Q$o\E}{};
        $in_block = $rest !~ $closer;
        return 1;
    }
    return 1 if $slash_ok && $l =~ m{^\s*//|\s//\s};
    return 1 if $hash_ok && $l =~ /^\s*#+(\s|$)|\s#\s/;
    return 1 if $l =~ m{^\s*(--\s|\{%-?\s*#|\*(\s|/|$))|<!--};
    return 0;
}

sub clip {
    my ($x, $max) = @_;
    my $chars = $x;
    utf8::decode($chars);
    return $x if length $chars <= $max;
    $chars = substr($chars, 0, $max - 3) . '...';
    utf8::encode($chars) if utf8::is_utf8($chars);
    return $chars;
}

my %about;
sub about_file {
    my $f = shift;
    return $about{$f} if exists $about{$f};
    my @hints;
    my @dir = split m{/}, $f;
    pop @dir;
    DIR: while (@dir) {
        my $d = join '/', @dir;
        for my $m ('composer.json', 'package.json') {
            open my $fh, '<', "$d/$m" or next;
            my $json = do { local $/; <$fh> };
            my ($name) = $json =~ /"name"\s*:\s*"([^"]+)"/;
            push @hints, sprintf 'package %s (%s/%s)', $name // '?', $d, $m;
            last DIR;
        }
        pop @dir;
    }
    if (open my $fh, '<', $f) {
        for (1 .. 40) {
            defined(my $l = <$fh>) or last;
            next unless $l =~ /copyright|\@author|\@package|\@license|Plugin Name:|Author URI:/i;
            chomp $l;
            $l =~ s|^[\s/*#!<{%-]*||;
            push @hints, 'header "' . clip($l, 100) . '"';
            last;
        }
    }
    return $about{$f} = @hints ? 'File: ' . join('; ', @hints) . "\n" : '';
}

sub prose {
    (my $l = shift) =~ s/$marker//;
    return $l !~ $directive && $l =~ /^[^@\s]/ && $l =~ /[A-Za-z]{3}/;
}

my (%bulk, %touched, %subject);
{
    my ($h, %count);
    open my $log, '-|', qw(git log --no-merges --no-renames --format=C%H%x09%s --name-only) or die "git log failed\n";
    while (<$log>) {
        chomp;
        if (/^C([0-9a-f]{40})\t(.*)$/) { $h = $1; $subject{$h} = $2; $count{$h} = 0 }
        elsif (length) { $count{$h}++; $touched{$_}{$h} = 1 }
    }
    $bulk{$_} = 1 for grep { $count{$_} > $BULK } keys %count;
    for my $f (keys %touched) {
        delete $touched{$f} unless grep { !$bulk{$_} } keys %{ $touched{$f} };
    }
}

my @found;
for my $f (@files) {
    next if !$touched{$f} || skip_file($f) || !-f $f || -B $f;
    open my $blame, '-|', 'git', 'blame', '-w', '--line-porcelain', 'HEAD', '--', $f or next;
    my (@time, @ours, @sha, @text, $h, $t, $m);
    while (<$blame>) {
        if (/^([0-9a-f]{40}) \d+ \d+/) { $h = $1 }
        elsif (/^committer-time (\d+)/) { $t = $1 }
        elsif (/^author-mail <([^>]*)>/) { my $addr = lc $1; $m = $webmail ? $addr eq $email : $addr =~ /\@\Q$domain\E$/ }
        elsif (/^\t(.*)$/) { push @time, $t; push @ours, $m && !$bulk{$h}; push @sha, $h; push @text, $1 }
    }
    close $blame;

    set_file($f);
    my @kind;
    for my $l (@text) {
        my $was_in = $in_block;
        my $c = is_comment($l);
        push @kind, $was_in ? 'comment' : $l !~ /\S/ ? 'blank' : !$c || $l =~ $knockout ? 'code'
            : $l =~ m{^\s*(//|\#|/\*|\*|<!--|\{%-?\s*(comment|\#)|\{\{!?--|\{\#|--\s)} ? 'comment' : 'code';
    }

    my $i = 0;
    while ($i <= $#text) {
        if ($kind[$i] ne 'comment') { $i++; next }
        my ($start, $ctime, $words, $legal) = ($i, 0, 0, 0);
        while ($i <= $#text && $kind[$i] eq 'comment') {
            $ctime = $time[$i] if $time[$i] > $ctime;
            $words ||= prose($text[$i]);
            $legal ||= $text[$i] =~ /copyright/i;
            $i++;
        }
        next if !$words || $legal;
        my ($seen, $end, $newest) = (0, $i - 1, undef);
        for (my $j = $i; $j <= $#text && $seen < 15; $j++) {
            last if $kind[$j] eq 'comment' && $seen;
            next unless $kind[$j] eq 'code';
            ($seen, $end) = ($seen + 1, $j);
            $newest = $j if $ours[$j] && $time[$j] > $ctime && (!defined $newest || $time[$j] > $time[$newest]);
        }
        next unless defined $newest;
        $end = $start + 39 if $end - $start > 39;
        my $s = clip($subject{ $sha[$newest] } // '', 80);
        my $excerpt = "== $f:" . ($start + 1) . "\n"
                    . about_file($f)
                    . "Code below changed later in " . substr($sha[$newest], 0, 9) . " \"$s\"\n"
                    . join('', map { sprintf "%d\t%s\n", $_ + 1, clip($text[$_], 200) } $start .. $end) . "\n";
        push @found, [$f, $excerpt];
    }
}

my ($fh, $in_batch, $last, %files_in, %per, @batches) = (undef, 0, '');
for my $c (@found) {
    if (!$fh || ($in_batch >= $BATCH && $c->[0] ne $last)) {
        push @batches, sprintf '%s/comments-%d.txt', $out, @batches + 1;
        open $fh, '>', $batches[-1] or die "Can't write $batches[-1]\n";
        $in_batch = 0;
    }
    print $fh $c->[1];
    $in_batch++;
    $per{ $batches[-1] }++;
    $files_in{ $batches[-1] }{ $c->[0] } = 1;
    $last = $c->[0];
}
close $fh if $fh;

my %all = map { $_->[0] => 1 } @found;
printf "%d comments in %d files, %d batches\n", scalar @found, scalar keys %all, scalar @batches;
printf "%s: %d comments in %d files\n", $_, $per{$_}, scalar keys %{ $files_in{$_} } for @batches;

my %where;
for (@found) {
    my @p = split m{/}, $_->[0];
    pop @p;
    $where{ @p ? join('/', @p[0 .. ($#p < 2 ? $#p : 2)]) : '(repo root)' }++;
}
my @top = (sort { $where{$b} <=> $where{$a} || $a cmp $b } keys %where)[0 .. 4];
print 'Most are in: ', join(', ', map { "$_ ($where{$_})" } grep { defined } @top), "\n" if @found;
