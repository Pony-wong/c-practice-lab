#include <stdio.h>
#include <string.h>
#include <ctype.h>

int main(void) {
    char s[51];
    scanf("%50s", s);
    int left = 0, right = strlen(s) - 1, same = 1;
    while (left < right) {
        if (tolower(s[left]) != tolower(s[right])) {
            same = 0;
            break;
        }
        left++;
        right--;
    }
    printf("%s\n", same ? "yes" : "no");
    return 0;
}
