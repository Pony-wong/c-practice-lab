#include <stdio.h>

int main(void) {
    char s[202];
    int count[26] = {0};
    fgets(s, sizeof(s), stdin);
    for (int i = 0; s[i] != '\0'; i++) {
        if (s[i] >= 'a' && s[i] <= 'z') {
            count[s[i] - 'a']++;
        }
    }
    int best = 0;
    for (int i = 1; i < 26; i++) {
        if (count[i] > count[best]) {
            best = i;
        }
    }
    printf("%c %d\n", 'a' + best, count[best]);
    return 0;
}
