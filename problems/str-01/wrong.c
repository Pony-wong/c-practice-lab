#include <stdio.h>
#include <string.h>

int main(void) {
    char s[51];
    scanf("%50s", s);
    int len = strlen(s);
    for (int i = 3; i <= len - 4; i++) {
        s[i] = '*';
    }
    printf("%s\n", s);
    return 0;
}
