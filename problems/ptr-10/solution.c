#include <stdio.h>

int main(void) {
    char s[] = "abcde";
    char *p = s + 1;
    printf("%s\n", p);
    *p = 'X';
    p += 2;
    printf("%c %s\n", *p, s);
    return 0;
}
