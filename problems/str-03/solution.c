#include <stdio.h>
#include <string.h>

int main(void) {
    char s[] = "code";
    s[2] = '\0';
    printf("%s %d\n", s, (int)strlen(s));
    printf("%d\n", (int)sizeof(s));
    return 0;
}
